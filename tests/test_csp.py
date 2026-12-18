"""Regression coverage for enforcing CSP on both Share Manager interfaces."""
import os
import re
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.db as app_db
import app.main as main
from app.config import settings
from app.db import Base
from app.models import (AdminSecurity, BillingTier, Customer, Integration,
                        JellyfinAccount, NewsBanner, Package, PackageEntitlement,
                        Subscription, SupportTicket, SupportTicketMessage)
from app.security import make_session, make_portal_session
from app.web_security import STRICT_CSP

ROOT = Path(__file__).resolve().parents[1]
ADMIN_PAGES = ("/", "/customers", "/customers?archived=1", "/tickets", "/tickets/closed",
               "/tickets/TKT-000001", "/tickets/TKT-000002", "/packages", "/payments", "/faqs",
               "/news", "/integrations", "/stream-limits", "/backups", "/audit-log", "/security",
               "/referrals", "/customers/1/history")
PORTAL_PAGES = ("/portal", "/portal/activity", "/portal/history", "/portal/tickets",
                "/portal/tickets/TKT-000001", "/portal/tickets/TKT-000002", "/portal/referrals",
                "/portal/faqs", "/portal/news", "/portal/security", "/portal/privacy")
# Quoted and markup-like values must survive JSON/data attributes and DOM updates
# as ordinary text, not create HTML attributes or event listeners.
CUSTOMER_NAME = 'Alice "O\'Neil" <test>'
SESSION_KEY = 'key" with <markup> & quotes'
LIVE_TITLE = '<img src=x onerror="window.injected=true">'


class CspMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            src = attrs.get("src", "")
            if not src.startswith("/static/"):
                self.errors.append(("non-local or inline script", src))
            else:
                self.scripts.append(src)
        if tag == "style" or "style" in attrs:
            self.errors.append(("inline style", tag))
        for name, value in attrs.items():
            if name.startswith("on"):
                self.errors.append(("inline handler", name))
            if name in ("src", "href") and (value or "").strip().lower().startswith("javascript:"):
                self.errors.append(("javascript URL", name))


def check_markup(html):
    parser = CspMarkup()
    parser.feed(html)
    assert not parser.errors, parser.errors
    for script in parser.scripts:
        assert (ROOT / "app" / urlsplit(script).path.lstrip("/")).is_file(), script


def test_all_templates_and_offline_page_have_no_inline_code():
    for path in list((ROOT / "app/templates").glob("*.html")) + [ROOT / "app/static/offline.html"]:
        source = path.read_text()
        assert not re.search(r"<style\b|\bstyle\s*=|\bon[a-z]+\s*=|javascript:", source, re.I), path
        for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", source, re.I | re.S):
            assert 'src="/static/' in m[1] and not m[2].strip(), path
    for path in (ROOT / "app/static").glob("*.js"):
        source = path.read_text()
        assert not re.search(r"{{|{%|<script\b|\bon(?:submit|click|change)\s*=\s*[\"']", source), path
        assert not re.search(r"\b(?:innerHTML|outerHTML|insertAdjacentHTML)\b", source), path


@pytest.fixture
def csp_installation(tmp_path, monkeypatch):
    """Independent SQLite fixture; no production DB, workers or real integrations."""
    engine = create_engine(f"sqlite:///{tmp_path / 'csp.sqlite'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    now = datetime.now(UTC).replace(tzinfo=None)
    with factory() as db:
        customer = Customer(id=1, name=CUSTOMER_NAME, email="alice@example.test",
                            plex_username="alice-plex", portal_username="alice",
                            portal_enabled=True, referral_code="12345")
        plex = Integration(id=1, kind="plex", name="Test Plex", enabled=False)
        jellyfin = Integration(id=2, kind="jellyfin", name="Test Jellyfin", enabled=False)
        package = Package(id=1, name="Test package")
        tier = BillingTier(id=1, package=package, name="Monthly", price=10)
        db.add_all([customer, plex, jellyfin, package, tier, AdminSecurity(id=1),
                    PackageEntitlement(package=package, integration=plex, resource_id="1", resource_name="Movies"),
                    Subscription(customer=customer, billing_tier=tier, status="active",
                                 current_period_start=now, current_period_end=now + timedelta(days=30)),
                    JellyfinAccount(integration_id=2, jellyfin_user_id="test", username="Jellyfin test"),
                    NewsBanner(title="Test announcement", body="News body", severity="info",
                               starts_at=now-timedelta(days=1), ends_at=now+timedelta(days=1)),
                    SupportTicket(id=1, reference="TKT-000001", customer=customer, category="technical",
                                  subject="Active test ticket", status="open", notifications_enabled=False),
                    SupportTicket(id=2, reference="TKT-000002", customer=customer, category="technical",
                                  subject="Archived test ticket", status="closed", closed_at=now,
                                  notifications_enabled=False)])
        db.flush()
        db.add(SupportTicketMessage(ticket_id=1, author_type="customer", author_label="Alice", body="Hello"))
        db.commit()

    def db_override():
        with factory() as db:
            yield db

    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(app_db, "SessionLocal", factory)
    monkeypatch.setattr(settings, "security_csp_enforce", True)
    monkeypatch.setattr(settings, "security_csrf_enabled", True)
    monkeypatch.setattr(settings, "session_cookie_secure", False)
    monkeypatch.setattr(settings, "backup_dir", str(tmp_path / "backups"))
    monkeypatch.setattr(settings, "attachment_dir", str(tmp_path / "attachments"))
    monkeypatch.setattr(main, "customer_live_sessions", lambda *a, **k: {
        "sessions": [{"session_key": SESSION_KEY, "title": LIVE_TITLE, "state": "playing", "player": "Test player"}],
        "error": None, "sampled_at": now,
    })

    stopped = []

    def stop(db, customer, session_key):
        assert customer.id == 1
        stopped.append(session_key)
        return {"title": "Test stream"}

    monkeypatch.setattr(main, "terminate_customer_session", stop)
    main.app.dependency_overrides[main.get_db] = db_override
    try:
        yield factory, stopped
    finally:
        main.app.dependency_overrides.pop(main.get_db, None)
        engine.dispose()


def test_rendered_admin_and_portal_pages_are_csp_compliant(csp_installation):
    client = TestClient(main.app, follow_redirects=False)
    for path in ("/login", "/portal/login", "/portal/privacy", "/static/offline.html"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert response.headers["Content-Security-Policy"] == STRICT_CSP
        check_markup(response.text)
    client.cookies.set("sm_session", make_session(), path="/")
    client.cookies.set("sm_portal_session", make_portal_session(1, 1), path="/portal")
    for path in ADMIN_PAGES + PORTAL_PAGES:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
        assert response.headers["Content-Security-Policy"] == STRICT_CSP, path
        check_markup(response.text)
    active = client.get("/tickets").text
    archived = client.get("/tickets/closed").text
    assert "Active test ticket" in active and "Archived test ticket" not in active
    assert "Archived test ticket" in archived and "Active test ticket" not in archived
    assert "/tickets/TKT-000002" in archived
    assert client.post("/tickets/TKT-000001/status", data={"status": "closed"}).status_code == 403
    token = re.search(r'name="_csrf" value="([a-f0-9]{64})"', client.get("/tickets/TKT-000001").text)[1]
    response = client.post("/tickets/TKT-000001/status", data={"status": "closed", "_csrf": token})
    assert response.status_code == 303 and response.headers["location"].startswith("/tickets/closed")
    assert "Active test ticket" in client.get("/tickets/closed").text


@pytest.mark.skipif(os.environ.get("SM_CSP_BROWSER") != "1",
                    reason="Set SM_CSP_BROWSER=1 after installing Playwright Chromium")
def test_browser_csp_end_to_end(csp_installation):
    """Real browser checks: enforced CSP plus UI interactions and CSRF on refreshed forms."""
    import uvicorn
    from playwright.sync_api import sync_playwright, expect

    factory, stopped = csp_installation
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(main.app, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        base = f"http://127.0.0.1:{port}"
        with sync_playwright() as pw:
            launch_options = {"headless": True}
            if os.environ.get("SM_CHROMIUM_EXECUTABLE"):
                launch_options["executable_path"] = os.environ["SM_CHROMIUM_EXECUTABLE"]
            browser = pw.chromium.launch(**launch_options)
            context = browser.new_context()
            # Record real browser policy violations, not just HTML source patterns.
            context.add_init_script("""
                window.cspViolations = [];
                document.addEventListener('securitypolicyviolation', e => {
                    window.cspViolations.push(e.violatedDirective + ' ' + e.blockedURI);
                });
            """)
            context.add_cookies([
                {"name": "sm_session", "value": make_session(), "url": base},
                {"name": "sm_portal_session", "value": make_portal_session(1, 1),
                 "domain": "127.0.0.1", "path": "/portal"},
            ])
            page = context.new_page()
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def go(path):
                response = page.goto(base + path, wait_until="load")
                assert response.status == 200, (path, response.status)
                assert response.headers["content-security-policy"] == STRICT_CSP
                assert not page.evaluate("window.cspViolations"), (path, page.evaluate("window.cspViolations"))
                assert not errors, (path, errors)

            for path in ADMIN_PAGES + PORTAL_PAGES:
                go(path)
            go("/tickets")
            expect(page.locator('aside a[href="/tickets"]')).to_have_class(re.compile(r"\bactive\b"))
            page.get_by_role("link", name="Closed", exact=True).click()
            expect(page.get_by_text("Archived test ticket")).to_be_visible()
            page.get_by_text("Archived test ticket").click()
            expect(page.locator("h1")).to_have_text("Archived test ticket")

            go("/customers")
            page.locator('[data-dialog-open="onboard-customer-modal"]').click()
            expect(page.locator("#onboard-customer-modal")).to_be_visible()
            page.locator("#onboard-customer-modal [data-dialog-close]").first.click()
            expect(page.locator("#onboard-customer-modal")).not_to_be_visible()
            # A cancelled destructive action must not POST.
            page.locator('[data-dialog-open="customer-edit-1"]').first.click()
            form = page.locator('form[action="/customers/1/portal/disable"]')
            expect(form).to_have_count(1)
            shown = []

            def cancel(dialog):
                shown.append(dialog.message)
                dialog.dismiss()

            page.once("dialog", cancel)
            form.locator("button").click()
            assert shown and CUSTOMER_NAME in shown[0]
            with factory() as db:
                assert db.get(Customer, 1).portal_enabled
            page.locator("#customer-edit-1 [data-dialog-close]").first.click()

            go("/integrations")
            page.locator("#jellyfin > details > summary").click()
            page.locator("#jellyfin-user-linking > summary").click()
            page.locator(".jf-search").first.fill("Alice")
            result = page.locator(".jf-result").first
            expect(result).to_contain_text(CUSTOMER_NAME)
            result.click()
            expect(page.locator('[data-jf-picker] input[name="customer_id"]').first).to_have_value("1")

            go("/portal")
            expect(page.locator("#portal-news-slot")).to_be_visible()
            page.locator("#portal-news-dismiss").click()
            expect(page.locator("#portal-news-slot")).not_to_be_visible()
            page.locator("#portal-news-toggle").click()
            expect(page.locator("#portal-news-slot")).to_be_visible()

            go("/portal/tickets/TKT-000001")
            page.locator('[name="enabled"][data-auto-submit]').check()
            expect(page.get_by_text("Ticket notification preference updated")).to_be_visible()
            with factory() as db:
                assert db.get(SupportTicket, 1).notifications_enabled

            # File upload and delete use CSRF-protected AJAX, with names as text.
            with page.expect_response(lambda r: "/attachments" in r.url and r.request.method == "POST") as uploaded:
                page.locator("[data-ticket-file-input]").set_input_files({
                    "name": "evidence 'quoted'.txt", "mimeType": "text/plain", "buffer": b"Test text",
                })
            assert uploaded.value.ok and uploaded.value.request.headers.get("x-csrf-token")
            expect(page.locator(".ticket-upload-item strong")).to_have_text("evidence 'quoted'.txt")
            with page.expect_response(lambda r: "/attachments/" in r.url and r.request.method == "DELETE") as removed:
                page.locator("[data-remove-id]").click()
            assert removed.value.ok and removed.value.request.headers.get("x-csrf-token")
            expect(page.locator(".ticket-upload-item")).to_have_count(0)

            go("/portal/activity")
            with page.expect_response("**/portal/api/activity", timeout=15000):
                pass
            expect(page.locator(".portal-live-card strong")).to_have_text(LIVE_TITLE)
            expect(page.locator(".portal-live-card img")).to_have_count(0)
            expect(page.locator('.portal-live-card input[name="_csrf"]')).to_have_value(re.compile("[a-f0-9]{64}"))
            expect(page.locator('.portal-live-card input[name="session_key"]')).to_have_value(SESSION_KEY)
            page.once("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Stop stream").click()
            expect(page.get_by_text("Stopped Test stream")).to_be_visible()
            assert stopped == [SESSION_KEY]
            assert not page.evaluate("window.injected === true")
            assert not page.evaluate("window.cspViolations")
            assert not errors, errors
            # Deliberately inject an inline script into an otherwise valid page:
            # the browser must refuse execution, not merely report a warning.
            page.evaluate("""() => {
                const script = document.createElement('script');
                script.textContent = 'window.injected = true';
                document.body.append(script);
            }""")
            page.wait_for_function("window.cspViolations.some(v => v.includes('script-src'))")
            assert not page.evaluate("window.injected === true")

            # Actual PWA fallback must work with no network, including its external CSS.
            go("/portal")
            page.wait_for_function("navigator.serviceWorker.controller?.scriptURL.endsWith('/portal/service-worker.js')")
            context.set_offline(True)
            page.goto(base + "/portal/activity", wait_until="load")
            expect(page.locator("h1")).to_have_text("Share Manager is unreachable")
            expect(page.locator("a.retry")).to_be_visible()
            assert page.locator("body").evaluate("(el) => getComputedStyle(el).display") == "grid"
            assert not page.evaluate("window.cspViolations")
            context.set_offline(False)
            page.locator("a.retry").click()
            expect(page.locator("h1")).to_have_text("Activity")
            browser.close()
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listener.close()
