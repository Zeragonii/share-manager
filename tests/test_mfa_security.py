import re
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.db as app_db
import app.main as main
import app.mfa_routes as mfa_routes
from app.config import settings
from app.db import Base
from app.models import AdminSecurity, AuditLog, Customer
from app.mfa import (code_at, consume_factor, encrypt_secret, generate_secret,
                     matching_counter, open_setup, replace_recovery_codes, seal_setup)
from app.security import hash_portal_password, make_session, make_portal_session
from app.web_security import LoginLimiter


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(settings, "app_secret", "review-test-secret-" + "a" * 48)
    monkeypatch.setattr(settings, "admin_username", "test-admin")
    monkeypatch.setattr(settings, "admin_password", "test-admin-password")
    monkeypatch.setattr(settings, "session_cookie_secure", True)
    monkeypatch.setattr(settings, "security_csrf_enabled", True)


def test_rfc_totp_and_replay(configured):
    # RFC 6238 SHA1 vector at t=59, reduced to six digits.
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert code_at(secret, 1) == "287082"
    assert matching_counter(secret, "287082", now=59) == 1
    assert matching_counter(secret, "287082", last_counter=1, now=59) is None
    record = SimpleNamespace(totp_secret=encrypt_secret(secret, "admin"), totp_last_counter=None,
                             totp_recovery_hashes=None)
    assert consume_factor(record, "287082", "admin", now=59)
    assert not consume_factor(record, "287082", "admin", now=59)
    codes = replace_recovery_codes(record, "admin")
    assert len(codes) == 8 and all(code not in record.totp_recovery_hashes for code in codes)
    assert not consume_factor(record, codes[0], "portal:10")
    assert consume_factor(record, codes[0], "admin")
    assert not consume_factor(record, codes[0], "admin")
    assert secret not in record.totp_secret


def test_enrollment_token_bound_to_owner_and_session(configured):
    secret = generate_secret()
    token = seal_setup(secret, "portal:1", "session-a")
    assert open_setup(token, "portal:1", "session-a") == secret
    for owner, binding in [("portal:2", "session-a"), ("portal:1", "session-b")]:
        with pytest.raises(ValueError):
            open_setup(token, owner, binding)
    with pytest.raises(ValueError):
        open_setup(token + "tampered", "portal:1", "session-a") if not token.endswith("=") else open_setup("bad", "portal:1", "session-a")


@pytest.fixture
def installation(configured, monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    with factory() as db:
        db.add_all([AdminSecurity(id=1, session_version="legacy"),
                    Customer(id=1, name="Alice", portal_enabled=True, portal_username="alice",
                             portal_password_hash=hash_portal_password("alice-password"), portal_session_version=1),
                    Customer(id=2, name="Bob", portal_enabled=True, portal_username="bob",
                             portal_password_hash=hash_portal_password("bob-password"), portal_session_version=1)])
        db.commit()

    def db_override():
        with factory() as db:
            yield db

    monkeypatch.setattr(app_db, "SessionLocal", factory)
    monkeypatch.setattr(main, "SessionLocal", factory)
    monkeypatch.setattr(main, "login_limiter", LoginLimiter())
    monkeypatch.setattr(mfa_routes, "login_limiter", LoginLimiter())
    main.app.dependency_overrides[main.get_db] = db_override
    try:
        yield factory
    finally:
        main.app.dependency_overrides.pop(main.get_db, None)
        engine.dispose()


def client():
    return TestClient(main.app, base_url="https://testserver", follow_redirects=False)


def token(response):
    assert response.status_code == 200, response.text[:500]
    return re.search(r'name="_csrf" value="([0-9a-f]{64})"', response.text).group(1)


def login(browser, path, username, password, otp=""):
    page = browser.get(path)
    return browser.post(path, data={"_csrf": token(page), "username": username, "password": password, "otp": otp})


def enroll(browser, path, password):
    page = browser.get(path)
    secret = re.search(r'class="mfa-key">([A-Z2-7]+)</code>', page.text).group(1)
    setup = re.search(r'name="setup_token" value="([^"]+)"', page.text).group(1)
    response = browser.post(path + "/mfa", data={"_csrf": token(page), "operation": "enable",
                            "password": password, "otp": code_at(secret, int(time.time()) // 30),
                            "setup_token": setup})
    assert response.status_code == 200, response.text[:500]
    codes = re.findall(r"<code>([a-f0-9]{5}(?:-[a-f0-9]{5}){3})</code>", response.text)
    assert len(codes) == 8
    assert response.headers["Cache-Control"] == "no-store"
    return codes


def test_customer_mfa_enable_login_recovery_and_isolation(installation):
    old = client()
    old.cookies.set("sm_portal_session", make_portal_session(1, 1), path="/portal")
    browser = client()
    assert login(browser, "/portal/login", "alice", "alice-password").status_code == 303
    codes = enroll(browser, "/portal/security", "alice-password")
    assert old.get("/portal/security").headers["location"] == "/portal/login"
    assert browser.get("/portal/security").status_code == 200
    assert browser.get("/audit-log").headers["location"] == "/login"
    bob = client()
    assert login(bob, "/portal/login", "bob", "bob-password").status_code == 303
    assert "Not enabled." in bob.get("/portal/security").text
    attempted = client()
    denied = login(attempted, "/portal/login", "alice", "alice-password")
    assert denied.status_code == 200 and "Invalid credentials" in denied.text
    assert "sm_portal_session" not in attempted.cookies
    assert login(attempted, "/portal/login", "alice", "alice-password", codes[0]).status_code == 303
    replay = client()
    assert login(replay, "/portal/login", "alice", "alice-password", codes[0]).status_code == 200
    assert "sm_portal_session" not in replay.cookies
    with installation() as db:
        assert db.query(AuditLog).filter(AuditLog.action == "auth.login.failed").count() >= 2
        assert db.get(Customer, 1).totp_secret
        assert not db.get(Customer, 2).totp_secret


def test_admin_mfa_revokes_legacy_and_customer_reset(installation):
    admin = client()
    legacy = client()
    legacy.cookies.set("sm_session", make_session(), path="/")
    assert login(admin, "/login", "test-admin", "test-admin-password").status_code == 303
    codes = enroll(admin, "/security", "test-admin-password")
    assert legacy.get("/security").headers["location"] == "/login"
    assert admin.get("/security").status_code == 200
    other = client()
    assert login(other, "/login", "test-admin", "test-admin-password").status_code == 200
    assert login(other, "/login", "test-admin", "test-admin-password", codes[0]).status_code == 303
    assert other.get("/security").status_code == 200
    customer = client()
    assert login(customer, "/portal/login", "alice", "alice-password").status_code == 303
    enroll(customer, "/portal/security", "alice-password")
    csrf = token(admin.get("/security"))
    reset = admin.post("/customers/1/portal/mfa/reset", data={"_csrf": csrf, "password": "test-admin-password",
                                                            "otp": codes[1], "confirmation": "RESET"})
    assert reset.status_code == 303 and "notice=" in reset.headers["location"]
    assert customer.get("/portal/security").headers["location"] == "/portal/login"
    with installation() as db:
        assert not db.get(Customer, 1).totp_secret
        assert db.query(AuditLog).filter(AuditLog.action == "auth.mfa.admin_reset").count() == 1
    assert login(client(), "/portal/login", "alice", "alice-password").status_code == 303
    csrf = token(admin.get("/security"))
    disabled = admin.post("/security/mfa", data={"_csrf": csrf, "operation": "disable",
                                               "password": "test-admin-password", "otp": codes[2]})
    assert disabled.status_code == 303 and "notice=" in disabled.headers["location"]
    assert other.get("/security").headers["location"] == "/login"
    assert login(client(), "/login", "test-admin", "test-admin-password").status_code == 303


def test_public_privacy_and_sensitive_routes_require_session(installation):
    anon = client()
    assert anon.get("/portal/privacy").status_code == 200
    assert anon.get("/audit-log").headers["location"] == "/login"
    assert anon.get("/audit-log/export").headers["location"] == "/login"
    assert anon.get("/backups/database").headers["location"] == "/login"
    assert anon.get("/portal/security").headers["location"] == "/portal/login"
    assert anon.post("/portal/security/mfa", data={"operation": "enable"}).status_code == 403
    assert anon.post("/customers/1/portal/mfa/reset", data={"confirmation": "RESET"}).status_code == 403
