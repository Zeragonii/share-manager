"""Shared browser security boundary, independent of individual business routes."""
import hashlib
import hmac
import re
import secrets
import time
from collections import deque
from threading import Lock
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.routing import APIRoute
from fastapi.responses import HTMLResponse, JSONResponse
from jinja2 import pass_context
from jinja2.ext import Extension

from .config import settings
from .security import serializer, portal_serializer

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
SEED_COOKIE = "sm_csrf_seed"

BASELINE_CSP = "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'"
# No inline script/style, eval, external scripts, or cross-origin AJAX. Data images
# are required for local TOTP QR codes; all other assets are served by Share Manager.
STRICT_CSP = (
    "default-src 'self'; script-src 'self'; script-src-attr 'none'; "
    "style-src 'self'; style-src-attr 'none'; img-src 'self' data:; "
    "connect-src 'self'; font-src 'self'; worker-src 'self'; manifest-src 'self'; "
    "frame-src 'none'; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'; form-action 'self'"
)


def seed_cookie_name():
    return "__Host-sm_csrf_seed" if settings.session_cookie_secure else SEED_COOKIE

SEED_RE = re.compile(r"[0-9a-f]{64}\Z")
FORM_RE = re.compile(r"""<form\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.I | re.S)
POST_RE = re.compile(r"""\bmethod\s*=\s*(?:"post"|'post'|post(?=\s|>))""", re.I)


def _portal(request):
    path = request.url.path
    return path == "/portal" or path.startswith("/portal/")


def _session_cookie(request):
    return ("sm_portal_session", "/portal", portal_serializer) if _portal(request) else ("sm_session", "/", serializer)


def token_for_request(request):
    name, _, _ = _session_cookie(request)
    raw = request.cookies.get(name)
    if raw:
        material = "session:" + raw
    else:
        seed = getattr(request.state, "csrf_seed", None) or request.cookies.get(seed_cookie_name(), "")
        if not SEED_RE.fullmatch(seed):
            return ""
        material = "anonymous:" + seed
    realm = "portal" if _portal(request) else "admin"
    return hmac.new(settings.app_secret.encode(), ("csrf/v1:" + realm + ":" + material).encode(),
                    hashlib.sha256).hexdigest()


@pass_context
def csrf_token(context):
    request = context.get("request")
    return token_for_request(request) if request is not None else ""


class CsrfTemplates(Extension):
    """Insert a token in literal POST forms.

    The preprocessing happens before Jinja compiles the template, so it works
    with inherited templates, macros and no-JS forms. Browser-created forms
    explicitly read the token from the meta element. Token values are hex only.
    """
    def preprocess(self, source, name, filename=None):
        if not name or not name.endswith(".html") or name == "portal_privacy.html":
            return source
        def inject(match):
            tag = match.group(0)
            if not POST_RE.search(tag):
                return tag
            return tag + '<input type="hidden" name="_csrf" value="{{ csrf_token() }}">'
        source = FORM_RE.sub(inject, source)
        return re.sub(r"</head\s*>", '<meta name="sm-csrf-token" content="{{ csrf_token() }}">'
                      '<script src="/static/security.js?v={{ app_version }}"></script>'
                      '<script src="/static/ui.js?v={{ app_version }}"></script></head>',
                      source, count=1, flags=re.I)


def _csrf_rejection(request):
    if "/api/" in request.url.path or request.headers.get("x-csrf-token") is not None:
        return JSONResponse({"error": "Security token expired or invalid. Refresh the page and try again."}, status_code=403)
    destination = "/portal" if _portal(request) else "/"
    return HTMLResponse(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Request blocked · Share Manager</title>'
        '<h1>Request blocked</h1><p>Your security token is missing or expired. No changes were made. '
        'Return to Share Manager, refresh the page and try again.</p>'
        f'<p><a href="{destination}">Return to Share Manager</a></p></html>', status_code=403)


class CsrfRoute(APIRoute):
    """Validate every unsafe application route before running its dependencies."""
    def get_route_handler(self):
        original = super().get_route_handler()

        async def guarded(request: Request):
            if not settings.security_csrf_enabled or request.method in SAFE_METHODS:
                return await original(request)
            # Reject explicit browser cross-origin submissions even if a token leaks.
            if request.headers.get("sec-fetch-site", "").lower() in {"cross-site", "same-site"}:
                return _csrf_rejection(request)
            # The external Host must be preserved by the trusted reverse proxy.
            # The token remains mandatory even when Origin is absent (older clients).
            origin = request.headers.get("origin")
            if origin is not None:
                try:
                    source = urlsplit(origin)
                    if (source.scheme not in {"http", "https"} or not source.netloc
                            or source.netloc.lower() != request.headers.get("host", "").lower()
                            or (settings.session_cookie_secure and source.scheme != "https")):
                        return _csrf_rejection(request)
                except ValueError:
                    return _csrf_rejection(request)
            expected = token_for_request(request)
            if not expected:
                return _csrf_rejection(request)
            token = request.headers.get("x-csrf-token")
            parsed_form = False
            try:
                if token is None:
                    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    if content_type not in {"application/x-www-form-urlencoded", "multipart/form-data"}:
                        return _csrf_rejection(request)
                    try:
                        form = await request.form()
                        parsed_form = True
                    except Exception:
                        return _csrf_rejection(request)
                    values = form.getlist("_csrf")
                    token = values[0] if len(values) == 1 else None
                if not isinstance(token, str) or not SEED_RE.fullmatch(token) or not hmac.compare_digest(expected, token):
                    return _csrf_rejection(request)
                # FastAPI sees the same Request and its already parsed form.
                return await original(request)
            finally:
                if parsed_form:
                    await request.close()

        return guarded


def install_security_middleware(app):
    @app.middleware("http")
    async def browser_security(request: Request, call_next):
        path = request.url.path
        if request.method == "GET" and path in {"/login", "/portal/login"}:
            seed = request.cookies.get(seed_cookie_name(), "")
            if not SEED_RE.fullmatch(seed):
                request.state.csrf_seed = secrets.token_hex(32)
        response = await call_next(request)
        if getattr(request.state, "csrf_seed", None):
            response.set_cookie(seed_cookie_name(), request.state.csrf_seed, httponly=True,
                                secure=settings.session_cookie_secure, samesite="lax", path="/")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers["Content-Security-Policy"] = (
            STRICT_CSP if settings.security_csp_enforce else BASELINE_CSP
        )
        # Keep the old monitoring mode available for staged troubleshooting.
        # With strict enforcement on, a duplicate report-only header is unnecessary.
        if (not settings.security_csp_enforce and settings.security_csp_report_only
                and "text/html" in response.headers.get("content-type", "")):
            response.headers["Content-Security-Policy-Report-Only"] = STRICT_CSP
        if settings.session_cookie_secure:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if not path.startswith("/static/"):
            response.headers.setdefault("Cache-Control", "no-store")
        # Reissue an existing signed cookie with Secure on HTML navigation,
        # preserving its original server-side expiry rather than extending it.
        if (settings.session_cookie_secure and request.method == "GET"
                and response.status_code == 200 and "text/html" in response.headers.get("content-type", "")
                and path != "/portal/privacy"):
            name, cookie_path, signer = _session_cookie(request)
            raw = request.cookies.get(name)
            if raw and not any(v.startswith(name + "=") for v in response.headers.getlist("set-cookie")):
                try:
                    _, issued = signer.loads(raw, max_age=settings.session_max_age_seconds, return_timestamp=True)
                    remaining = int(settings.session_max_age_seconds - (time.time() - issued.timestamp()))
                    if remaining > 0:
                        response.set_cookie(name, raw, max_age=remaining, httponly=True,
                                            secure=True, samesite="lax", path=cookie_path)
                except Exception:
                    pass
        return response


class LoginLimiter:
    """Bounded, process-local rolling counters; proxy addresses must be trusted by Uvicorn."""
    def __init__(self, window=900, capacity=20000, clock=time.monotonic):
        self.window = window
        self.capacity = capacity
        self.clock = clock
        self.buckets = {}
        self.lock = Lock()
        self.last_cleanup = 0

    def _keys(self, realm, request, username):
        host = request.client.host if request.client else "unknown"
        user = hashlib.sha256(username.strip().casefold().encode()).hexdigest()
        return ((realm, "ip", host), (realm, "account", user), (realm, "pair", host, user))

    def admit(self, realm, request, username):
        now = self.clock()
        cutoff = now - self.window
        keys = self._keys(realm, request, username)
        with self.lock:
            if now - self.last_cleanup >= 60 or len(self.buckets) >= self.capacity:
                self.buckets = {k: v for k, v in self.buckets.items() if v and v[-1] > cutoff}
                self.last_cleanup = now
            for key, limit in zip(keys, (100, 10, 5)):
                bucket = self.buckets.get(key)
                if bucket:
                    while bucket and bucket[0] <= cutoff:
                        bucket.popleft()
                    if len(bucket) >= limit:
                        return False
            if len(self.buckets) + sum(k not in self.buckets for k in keys) > self.capacity:
                return False
            for key in keys:
                self.buckets.setdefault(key, deque()).append(now)
            return True

    def success(self, realm, request, username):
        with self.lock:
            for key in self._keys(realm, request, username)[1:]:
                self.buckets.pop(key, None)


login_limiter = LoginLimiter()
