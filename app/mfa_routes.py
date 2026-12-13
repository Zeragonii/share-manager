"""Optional local administrator and customer authenticator enrolment."""
import secrets
from urllib.parse import quote_plus

from fastapi import Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import AdminSecurity, AuditLog, Customer
from .security import (make_session, make_portal_session, read_portal_session,
                       serializer, valid_credentials, verify_portal_password)
from .web_security import login_limiter, token_for_request
from .mfa import (clear_factor, consume_factor, encrypt_secret, generate_secret,
                  matching_counter, open_setup, qr_data_uri, recovery_hashes,
                  replace_recovery_codes, seal_setup, strong_secret_configured)


def _admin_state(db, lock=False):
    row = db.get(AdminSecurity, 1, with_for_update=lock)
    if row is None:
        row = AdminSecurity(id=1, session_version="legacy")
        db.add(row)
        db.flush()
    return row


def _admin_current(request, row):
    try:
        payload = serializer.loads(request.cookies.get("sm_session", ""), max_age=settings.session_max_age_seconds)
        return payload.get("mfa_version", "legacy") == row.session_version
    except Exception:
        return False


def _customer_locked(request, db, portal_customer):
    customer = portal_customer(request, db)
    if not customer:
        return None
    customer = db.query(Customer).filter(Customer.id == customer.id).populate_existing().with_for_update().first()
    payload = read_portal_session(request) or {}
    if (not customer or not customer.portal_enabled or customer.archived or customer.status == "cancelled"
            or payload.get("version") != int(customer.portal_session_version or 1)):
        return None
    return customer


def _audit(db, owner, action, customer_id=None):
    db.add(AuditLog(actor=owner, action=action, target_type="customer" if customer_id is not None else "authentication",
                    target_id=str(customer_id) if customer_id is not None else "admin",
                    detail="Two-factor security settings changed; prior sessions revoked"))


def _setup_context(request, row, owner, account):
    allowed = strong_secret_configured() and (settings.session_cookie_secure or request.url.scheme == "https")
    result = {"mfa_enabled": bool(row.totp_secret), "mfa_recovery_count": len(recovery_hashes(row)),
              "setup_allowed": allowed, "setup_secret": "", "setup_token": "", "setup_qr": ""}
    if not row.totp_secret and allowed:
        secret = generate_secret()
        result.update(setup_secret=secret, setup_token=seal_setup(secret, owner, token_for_request(request)),
                      setup_qr=qr_data_uri(secret, account))
    return result


def _redirect(path, message, error=True):
    return RedirectResponse(path + ("?error=" if error else "?notice=") + quote_plus(message), status_code=303)


def _new_session(response, row, portal):
    if portal:
        response.set_cookie("sm_portal_session", make_portal_session(row.id, row.portal_session_version),
                            httponly=True, secure=settings.session_cookie_secure, samesite="lax",
                            max_age=settings.session_max_age_seconds, path="/portal")
    else:
        response.set_cookie("sm_session", make_session(row.session_version),
                            httponly=True, secure=settings.session_cookie_secure, samesite="lax",
                            max_age=settings.session_max_age_seconds, path="/")
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def register_mfa_routes(app, auth, render, portal_customer):
    @app.get("/security", response_class=HTMLResponse)
    def admin_security(request: Request, db: Session = Depends(get_db)):
        gate = auth(request)
        if gate:
            return gate
        row = _admin_state(db)
        ctx = _setup_context(request, row, "admin", settings.admin_username)
        return render(request, "admin_security.html", **ctx, error=request.query_params.get("error"),
                      notice=request.query_params.get("notice"))

    @app.get("/portal/security", response_class=HTMLResponse)
    def customer_security(request: Request, db: Session = Depends(get_db)):
        customer = portal_customer(request, db)
        if not customer:
            return RedirectResponse("/portal/login", status_code=303)
        ctx = _setup_context(request, customer, f"portal:{customer.id}", customer.portal_username or customer.name)
        return render(request, "portal_security.html", customer=customer, **ctx, error=request.query_params.get("error"),
                      notice=request.query_params.get("notice"))

    def change(request, row, owner, password, otp, operation, setup_token, db, portal):
        path = "/portal/security" if portal else "/security"
        account = row.portal_username if portal else settings.admin_username
        realm = "portal-security" if portal else "admin-security"
        if not login_limiter.admit(realm, request, account or owner):
            return _redirect(path, "Too many attempts. Try again in a few minutes.")
        password_ok = verify_portal_password(password, row.portal_password_hash) if portal else valid_credentials(settings.admin_username, password)
        if not password_ok:
            return _redirect(path, "Incorrect password or two-factor code.")
        codes = None
        if operation == "enable":
            if row.totp_secret:
                return _redirect(path, "Two-factor authentication is already enabled.")
            if not strong_secret_configured() or not (settings.session_cookie_secure or request.url.scheme == "https"):
                return _redirect(path, "Enable HTTPS and configure a strong persistent APP_SECRET first.")
            try:
                secret = open_setup(setup_token, owner, token_for_request(request))
                counter = matching_counter(secret, otp)
                if counter is None:
                    return _redirect(path, "Invalid code. Open Security again and scan the new setup key.")
                row.totp_secret = encrypt_secret(secret, owner)
                row.totp_last_counter = counter
                codes = replace_recovery_codes(row, owner)
            except ValueError as exc:
                return _redirect(path, str(exc))
        elif operation in {"disable", "recovery"}:
            if not row.totp_secret or not consume_factor(row, otp, owner):
                return _redirect(path, "Incorrect password or two-factor code. Wait for a new authenticator code if the previous one was just used.")
            if operation == "disable":
                clear_factor(row)
            else:
                codes = replace_recovery_codes(row, owner)
        else:
            return _redirect(path, "Unknown security operation.")
        if portal:
            row.portal_session_version = int(row.portal_session_version or 1) + 1
        else:
            row.session_version = secrets.token_hex(32)
        event = {"enable": "auth.mfa.enabled", "disable": "auth.mfa.disabled", "recovery": "auth.mfa.recovery_rotated"}[operation]
        _audit(db, owner if portal else settings.admin_username, event, row.id if portal else None)
        db.commit()
        login_limiter.success(realm, request, account or owner)
        if codes:
            # Standalone one-time screen; no forms tied to the prior session.
            response = render(request, "mfa_recovery.html", codes=codes, return_path=path, customer=row if portal else None)
        else:
            response = _redirect(path, "Two-factor authentication disabled. Other sessions have been signed out.", error=False)
        return _new_session(response, row, portal)

    @app.post("/security/mfa")
    def admin_mfa_change(request: Request, operation: str = Form(...), password: str = Form(...),
                         otp: str = Form(...), setup_token: str = Form(""), db: Session = Depends(get_db)):
        gate = auth(request)
        if gate:
            return gate
        row = _admin_state(db, lock=True)
        if not _admin_current(request, row):
            return RedirectResponse("/login", status_code=303)
        return change(request, row, "admin", password, otp, operation, setup_token, db, False)

    @app.post("/portal/security/mfa")
    def customer_mfa_change(request: Request, operation: str = Form(...), password: str = Form(...),
                            otp: str = Form(...), setup_token: str = Form(""), db: Session = Depends(get_db)):
        customer = _customer_locked(request, db, portal_customer)
        if not customer:
            return RedirectResponse("/portal/login", status_code=303)
        return change(request, customer, f"portal:{customer.id}", password, otp, operation, setup_token, db, True)

    @app.post("/customers/{customer_id}/portal/mfa/reset")
    def customer_mfa_reset(request: Request, customer_id: int, password: str = Form(...),
                           otp: str = Form(""), confirmation: str = Form(""), db: Session = Depends(get_db)):
        gate = auth(request)
        if gate:
            return gate
        row = _admin_state(db, lock=True)
        if not _admin_current(request, row):
            return RedirectResponse("/login", status_code=303)
        if confirmation.strip() != "RESET":
            return _redirect("/customers", "Type RESET to confirm the customer's two-factor reset.")
        if not login_limiter.admit("admin-security", request, settings.admin_username):
            return _redirect("/customers", "Too many security attempts. Try again in a few minutes.")
        if not valid_credentials(settings.admin_username, password):
            return _redirect("/customers", "Incorrect administrator password or two-factor code.")
        customer = db.query(Customer).filter(Customer.id == customer_id).with_for_update().first()
        if not customer or not customer.totp_secret:
            return _redirect("/customers", "Customer has no enabled two-factor authentication.")
        if row.totp_secret and not consume_factor(row, otp, "admin"):
            return _redirect("/customers", "Incorrect administrator password or two-factor code.")
        clear_factor(customer)
        customer.portal_session_version = int(customer.portal_session_version or 1) + 1
        _audit(db, settings.admin_username, "auth.mfa.admin_reset", customer.id)
        db.commit()
        login_limiter.success("admin-security", request, settings.admin_username)
        return _redirect("/customers", "Customer two-factor authentication reset; prior portal sessions revoked.", error=False)
