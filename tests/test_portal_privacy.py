from pathlib import Path

from starlette.requests import Request

import app.main as main


def test_privacy_policy_public_without_customer_session():
    request = Request({"type": "http", "method": "GET", "path": "/portal/privacy",
                       "headers": [], "query_string": b"", "scheme": "https",
                       "server": ("testserver", 443), "root_path": ""})
    response = main.portal_privacy(request)
    assert response.status_code == 200
    body = response.body.decode()
    assert "<h1>Privacy Policy</h1>" in body
    assert "Portal usage" in body
    assert "stream-limit enforcement" in body
    assert 'href="/portal"' in body
    assert 'href="/portal/tickets"' in body
    assert "/portal/privacy" not in main.PORTAL_ANALYTICS_PAGE_FIELDS


def test_discreet_footer_on_customer_pages_and_login():
    root = Path("app/templates")
    footer = (root / "_portal_privacy_footer.html").read_text()
    assert 'href="/portal/privacy">Privacy Policy</a>' in footer
    for page in ("dashboard", "activity", "history", "referrals", "faqs", "news",
                 "tickets", "ticket_detail", "login"):
        content = (root / f"portal_{page}.html").read_text()
        assert "{% include '_portal_privacy_footer.html' %}" in content
        assert content.index("_portal_privacy_footer.html") < content.index("</main>")
    dashboard = (root / "portal_dashboard.html").read_text()
    assert "Share Manager records basic first-party usage statistics" not in dashboard
    assert "<strong>Portal analytics</strong>" not in dashboard


def test_sign_in_renders_policy_link():
    html = main.templates.env.get_template("portal_login.html").render(app_version="test", error=None)
    assert 'href="/portal/privacy">Privacy Policy</a>' in html
