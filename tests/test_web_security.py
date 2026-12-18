import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient
from jinja2 import Environment, DictLoader
from starlette.requests import Request as StarletteRequest

import app.main as main
from app.config import Settings, settings
from app.security import make_session, make_portal_session
from app.web_security import (CsrfRoute, CsrfTemplates, LoginLimiter,
                              csrf_token, install_security_middleware, token_for_request)


def fake_request(path="/", cookie="", ip="192.0.2.1"):
    return StarletteRequest({"type": "http", "method": "GET", "path": path,
                             "scheme": "https", "server": ("testserver", 443),
                             "headers": [(b"cookie", cookie.encode())], "query_string": b"",
                             "client": (ip, 12345), "root_path": ""})


@pytest.fixture
def browser(monkeypatch):
    monkeypatch.setattr(settings, "security_csrf_enabled", True)
    monkeypatch.setattr(settings, "security_csp_enforce", True)
    monkeypatch.setattr(settings, "security_csp_report_only", True)
    monkeypatch.setattr(settings, "session_cookie_secure", True)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.router.route_class = CsrfRoute
    install_security_middleware(app)
    state = {"writes": 0}
    env = Environment(loader=DictLoader({"login.html": '<html><head></head><body><form method="post"><input name="value"></form></body></html>'}),
                      extensions=[CsrfTemplates])
    env.globals["csrf_token"] = csrf_token

    @app.get("/login")
    def login(request: Request):
        return HTMLResponse(env.get_template("login.html").render(request=request, app_version="test"))

    @app.post("/login")
    def post(value: str = Form(...)):
        state["writes"] += 1
        return {"value": value}

    @app.post("/upload")
    async def upload(file: UploadFile = File(...)):
        state["writes"] += 1
        return {"bytes": len(await file.read())}

    @app.post("/api/write")
    def api(data: dict):
        state["writes"] += 1
        return data

    @app.delete("/api/write")
    def delete():
        state["writes"] += 1
        return {"ok": True}

    return TestClient(app, base_url="https://testserver"), state


def page_token(response):
    return re.search(r'name="_csrf" value="([0-9a-f]{64})"', response.text).group(1)


def test_csrf_form_json_upload_and_delete(browser):
    client, state = browser
    page = client.get("/login")
    token = page_token(page)
    assert "__Host-sm_csrf_seed=" in page.headers["set-cookie"]
    assert "Secure" in page.headers["set-cookie"]
    assert "HttpOnly" in page.headers["set-cookie"]
    assert client.post("/login", data={"value": "hello"}).status_code == 403
    assert client.post("/login", data={"value": "hello", "_csrf": "f" * 64}).status_code == 403
    assert client.post("/login", data={"value": "hello", "_csrf": token},
                       headers={"Origin": "https://attacker.test"}).status_code == 403
    assert client.post("/login", data={"value": "hello", "_csrf": token},
                       headers={"Sec-Fetch-Site": "same-site"}).status_code == 403
    assert client.post("/api/write", json={"test": True}).status_code == 403
    assert state["writes"] == 0
    ok = client.post("/login", data={"value": "hello", "_csrf": token},
                     headers={"Origin": "https://testserver", "Sec-Fetch-Site": "same-origin"})
    assert ok.json() == {"value": "hello"}
    assert client.post("/upload", data={"_csrf": token},
                       files={"file": ("a.dump", b"hello")}).json() == {"bytes": 5}
    assert client.post("/upload", headers={"X-CSRF-Token": token},
                       files={"file": ("a.txt", b"hi")}).json() == {"bytes": 2}
    assert client.post("/api/write", json={"test": True}, headers={"X-CSRF-Token": token}).json() == {"test": True}
    assert client.delete("/api/write", headers={"X-CSRF-Token": token}).json() == {"ok": True}
    assert state["writes"] == 5


def test_csrf_tokens_are_realm_and_session_bound():
    admin = make_session()
    customer = make_portal_session(10, 1)
    a = token_for_request(fake_request("/", "sm_session=" + admin))
    p = token_for_request(fake_request("/portal", "sm_session=" + admin + "; sm_portal_session=" + customer))
    p2 = token_for_request(fake_request("/portal", "sm_portal_session=" + make_portal_session(11, 1)))
    assert len(a) == len(p) == 64 and len({a, p, p2}) == 3
    assert token_for_request(fake_request("/portal", "sm_session=" + admin)) == ""


def test_all_templates_compile_and_literal_post_forms_receive_tokens():
    extension = CsrfTemplates(main.templates.env)
    for path in Path("app/templates").glob("*.html"):
        raw = path.read_text()
        processed = extension.preprocess(raw, path.name)
        original_posts = re.findall(r"""<form\b[^>]*\bmethod\s*=\s*["']post["']""", raw, re.I | re.S)
        assert processed.count('name="_csrf"') == len(original_posts), path.name
        main.templates.env.get_template(path.name)


def test_security_headers_and_documentation_disabled(browser):
    client, _ = browser
    response = client.get("/login")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    policy = response.headers["Content-Security-Policy"]
    assert "script-src 'self'" in policy
    assert "style-src 'self'" in policy
    assert "script-src-attr 'none'" in policy
    assert "style-src-attr 'none'" in policy
    assert "'unsafe-inline'" not in policy and "'unsafe-eval'" not in policy
    assert "Content-Security-Policy-Report-Only" not in response.headers
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Strict-Transport-Security"]
    assert not any(route.path in {"/docs", "/redoc", "/openapi.json"} for route in main.app.routes)
    for route in main.app.routes:
        if set(getattr(route, "methods", ()) or ()) & {"POST", "PUT", "PATCH", "DELETE"}:
            assert isinstance(route, CsrfRoute), route.path


def test_secure_cookie_upgrade_preserves_signed_cookie(browser):
    client, _ = browser
    raw = make_session()
    client.cookies.set("sm_session", raw, path="/")
    response = client.get("/login")
    session_header = next(h for h in response.headers.get_list("set-cookie") if h.startswith("sm_session="))
    assert raw in session_header and "Secure" in session_header and "HttpOnly" in session_header


def test_login_rate_limiter_pair_account_ip_and_expiry():
    now = [1000]
    limiter = LoginLimiter(clock=lambda: now[0])
    r = fake_request()
    for _ in range(5):
        assert limiter.admit("portal", r, "alice")
    assert not limiter.admit("portal", r, "alice")
    assert limiter.admit("admin", r, "alice")
    r2 = fake_request(ip="192.0.2.2")
    for _ in range(5):
        assert limiter.admit("portal", r2, "alice")
    assert not limiter.admit("portal", fake_request(ip="192.0.2.3"), "alice")
    now[0] += 901
    assert limiter.admit("portal", r, "alice")
    limiter.success("portal", r, "alice")
    for _ in range(99):
        assert limiter.admit("portal", r, f"unique{_}")
    assert not limiter.admit("portal", r, "another")


def test_strict_credentials_reject_defaults():
    with pytest.raises(ValueError, match="APP_SECRET"):
        Settings(database_url="postgresql+psycopg://u:p@localhost/db",
                 app_secret="dev-only-change-me", admin_password="changeme",
                 security_require_strong_credentials=True)


def test_csp_report_only_fallback_does_not_disable_csrf(browser, monkeypatch):
    client, state = browser
    monkeypatch.setattr(settings, "security_csp_enforce", False)
    page = client.get("/login")
    assert "script-src" not in page.headers["Content-Security-Policy"]
    assert "script-src 'self'" in page.headers["Content-Security-Policy-Report-Only"]
    assert client.post("/login", data={"value": "missing token"}).status_code == 403
    assert state["writes"] == 0
    monkeypatch.setattr(settings, "security_csp_report_only", False)
    assert "Content-Security-Policy-Report-Only" not in client.get("/login").headers
