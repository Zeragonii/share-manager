# Share Manager 0.20.3 — Strict CSP rollout

From 0.20.3, the stricter browser policy is **enforced by default**. The legacy inline JavaScript, event handlers and styles have been migrated to same-origin assets. The policy allows local scripts, styles, fonts, manifests, workers and requests; local/data images (needed for TOTP QR codes); and same-origin form submissions. It blocks inline script/style, eval, cross-origin scripts and connections, frames and objects. CSP is defense-in-depth and does not replace CSRF, authorization or output escaping.

For existing HTTPS installations, keep your previous security configuration (including `SECURITY_CSRF_ENABLED=true`, `SESSION_COOKIE_SECURE=true`, strong credentials and the trusted proxy configuration). Optionally make the new default explicit:

~~~yaml
SECURITY_CSP_ENFORCE: "true"
SECURITY_CSP_REPORT_ONLY: "true"
~~~

The report-only setting is now used **only** when enforcement is explicitly off. Existing deployments that have `SECURITY_CSP_REPORT_ONLY=true` need no change to receive enforcement. Do not disable CSRF to troubleshoot a CSP warning. No schema changes or secret rotation are needed. On staging, verify admin and portal login, navigation, confirmations, support ticket archive/detail/replies and attachments, customer edits, billing, library selection, live stream stopping, notification actions, local QR rendering, offline fallback and browser console. Refresh open tabs/PWAs after upgrade so the new versioned assets are loaded. Stock FastAPI interactive documentation uses external/inline assets and is intentionally not supported under strict CSP; keep `SECURITY_API_DOCS=false` in production.

If an unexpected frontend regression requires diagnosis, isolate the application first and temporarily set `SECURITY_CSP_ENFORCE=false` with `SECURITY_CSP_REPORT_ONLY=true`. This restores the original enforced baseline and emits strict violations in the console; it **does not** alter CSRF or authentication. Re-enable enforcement before restoring public access. To run the optional real-browser regression locally, install Playwright and Chromium (`python -m pip install playwright`; `python -m playwright install chromium`), then run:

~~~bash
DATABASE_URL=postgresql+psycopg://sharemanager:test@127.0.0.1:5432/sharemanager SM_CSP_BROWSER=1 python -m pytest -q tests/test_csp.py
~~~

The browser regression uses a temporary SQLite fixture and mocked external integrations, never a production database. It checks page navigation, dialogs, destructive-action cancellation, customer lookup, news, ticket preferences, CSRF on dynamically refreshed live-playback forms and deliberate inline-script rejection.

---

# Share Manager 0.20.0 security review and deployment

**Release gate:** the review branch contains VERSION 0.20.0. Do not merge into main or create a v0.20.0 tag until the operator explicitly approves publication. The existing release workflow publishes automatically when VERSION changes on main. The review branch runs tests and dependency scanning only.

## Deployment

Take a normal database backup and retain a copy of the current container image, app configuration and the persistent APP_SECRET. Keep the secret outside the database backup. Use a unique random secret of at least 32 characters and a strong unique administrator password of at least 12 characters; do not rotate an existing good secret during this upgrade (it signs sessions and protects stored integration credentials).

For an HTTPS deployment behind Nginx Proxy Manager / Authentik, pass these into the app container (Compose now wires the same variables from .env):

~~~yaml
SESSION_COOKIE_SECURE: "true"
SECURITY_REQUIRE_STRONG_CREDENTIALS: "true"
SECURITY_API_DOCS: "false"
SECURITY_CSRF_ENABLED: "true"
SECURITY_CSP_REPORT_ONLY: "true"
FORWARDED_ALLOW_IPS: "<actual trusted reverse-proxy IP or CIDR>"
~~~

Use the real proxy IP or a narrowly isolated proxy-only CIDR; never set a wildcard on an exposed backend. Uvicorn consumes FORWARDED_ALLOW_IPS. Preserve the browser-facing Host header (including a nonstandard port when used) and pass X-Forwarded-Proto and X-Forwarded-For from trusted infrastructure. With secure cookies enabled, POST origins must be HTTPS. NPM should replace untrusted forwarding headers rather than blindly trusting a client-supplied chain. Verify that the backend port is inaccessible publicly except through the intended proxy. Keep Authentik covering every administrator route, including /security and /api; keep the customer /portal routes publicly reachable where intended. No Authentik provider or SSO change is required by this release.

Compatibility defaults: insecure HTTP cookies remain supported for local development; credential validation warns rather than refusing startup unless SECURITY_REQUIRE_STRONG_CREDENTIALS is true. Do not enable strict mode until existing credentials meet the documented requirements. Secure cookies prevent direct HTTP logins and enable HSTS on HTTPS. API docs are disabled by default; setting SECURITY_API_DOCS=true restores them (not recommended on public deployments). Existing internal API routes remain available and authenticated.

The new schema is additive (three nullable customer columns and the admin_security singleton table). Startup applies it using the existing migration mechanism. No password resets or forced MFA enrolment. Existing valid cookies keep their original signed expiration and are reissued with Secure on HTML navigation if configured; changing MFA or password revokes old sessions. Old open forms may need a refresh; the CSRF rejection page tells users how to recover. Service workers' static caches are versioned again.

## MFA

Administrators: open Security in the sidebar. Customers: Account → Security → Manage 2FA. Scan the locally generated QR or enter the manual key; confirm the current password and a six-digit authenticator code. Save the eight displayed recovery codes securely. Login accepts a current authenticator or unused recovery code in the optional field; the field is ignored for users who have not enrolled. A code used for enrolment or sign-in cannot be reused in the same time step. Wait for the next code when necessary. The server clock must be accurate.

Secrets are encrypted with a domain-separated key derived from APP_SECRET. Recovery codes are stored as keyed hashes, not readable codes; each is consumed once under a database row lock. Setup tokens are encrypted, expire after ten minutes and bind to the initiating account and session. MFA changes rotate the customer session version or administrator factor generation; the current browser receives a replacement cookie. Recovery-code rotation requires current password and factor and revokes other sessions. A customer who loses their authenticator and recovery codes can contact the administrator; verify identity before resetting the factor from the customer record. The reset requires administrator password and their own factor if enabled; it revokes customer sessions and creates an audit event.

If the local administrator loses both authenticator and recovery codes, a trusted operator with shell access to the application container can run:

~~~bash
docker compose exec app python -m app.mfa_recovery --confirm RESET-ADMIN-MFA
~~~

This resets only local administrator MFA, revokes all previous admin cookies and writes an audit entry. It does not bypass Authentik or change the administrator password. Re-enrol after recovery. The command is not exposed as an HTTP route.

## Protections and limits

- CSRF: session-derived token in all literal POST forms (including generated forms), custom header in same-origin mutation fetches, rejection of explicit cross-origin browser submissions. The route guard runs before handlers and dependencies; existing request-form parsing is reused, including multipart uploads. Safe GET routes are intentionally not token-gated; the existing portal analytics, unread markers and referral allocation can still write non-security-sensitive data during navigation. Never introduce a sensitive business mutation via GET.
- Login throttling: rolling 15-minute windows, 5 attempts per address/account, 10 per account across addresses, 100 per IP, separate realms. Attempts are reserved under a lock; success clears account/pair counters but retains IP budget. Memory is bounded. Counters are process-local and reset on restart; multiple replicas need a shared limiter or equivalent proxy controls. Rejected admitted attempts are audited; already-throttled floods are not individually written to the database. Proxy-level rate limiting and body limits are still recommended.
- Headers: anti-framing, MIME sniffing protection, referrer and permissions controls, baseline enforced CSP and a stricter report-only CSP. The stricter policy intentionally does not block legacy inline scripts/styles; report-only violations are visible in browser developer tools, no external collection endpoint. An enforced nonce-based policy requires a separate frontend refactor.
- SQL injection, XSS and authorization are not proven absent by these changes. This is not a penetration test. Verify the live proxy and deployment separately. MFA is optional, not a substitute for Authentik or network isolation.
- The public /portal/privacy remains a static read-only template; it requires no customer session and does not track visits.

## Review before release

- Test suite and dependency-audit jobs must be reviewed; investigate failures and vulnerabilities rather than bypassing checks. The publication workflow also runs the dependency audit before creating the release tag or publishing an image. The initial review scan found known vulnerabilities in python-multipart 0.0.20; the candidate now pins 0.0.31, the highest fixed version identified by that scan.
- Stage against a disposable copy of PostgreSQL, not the live database. Verify existing no-MFA admin and customer sessions, both sign-in/out flows, customer/account isolation, passwords, bulk grant, ticket upload/download/delete, push subscriptions, payment recording, restore upload and NEXA forms. Check browser console for unexpected script errors. Confirm Secure/HttpOnly/SameSite cookie flags and public API-doc 404s; verify Authentik cannot be bypassed directly.
- Test optional MFA enrolment and logout/login for both realms, rejection of missing/incorrect/replayed codes, recovery codes, rotation, disable, administrator customer reset, and offline admin recovery. Test two different customer accounts and ensure one cannot access another's records.
- Test old open tabs, same-origin POSTs and cross-origin/tokenless requests; verify 403 without side effects. Test reverse proxy trusted-client IP behavior. Check the privacy page signed out.
- Test backup and restore from a pre-0.20.0 snapshot and a post-upgrade snapshot. Existing restore requires restart. Restoring earlier customer rows can restore older passwords, session generations and MFA enrolment state; a pre-MFA dump restores customers without MFA after migration. A pre-MFA dump does not contain the admin_security table, so existing local admin MFA state may remain. Review and revoke/reset affected sessions and re-enrol as appropriate; keep offline operator recovery available. Do not assume a database restore preserves current security settings.

## Rollback

Prefer fixing forward once anyone enables MFA. A downgrade to 0.19.6 does not enforce the new factors, so never expose a downgraded instance publicly while relying on 2FA. For an emergency rollback, isolate the backend/portal, retain the pre-upgrade backup and new data, and restore the prior version/config under operator control. Do not rotate APP_SECRET casually: existing encrypted secrets and signed sessions depend on it.

Temporary CSRF opt-out is available for diagnosis on a private/staging instance only; re-enable before public exposure. Never disable Authentik or weaken proxy access to troubleshoot this release.
