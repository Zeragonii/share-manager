## v0.20.3 — Enforced browser Content Security Policy

- Strict same-origin Content Security Policy is **enforced by default** in both administrator and customer interfaces. Inline scripts, inline event handlers, inline styles, cross-origin scripts and AJAX, framing and plugin objects are blocked; data images remain available for the local MFA QR code.
- Migrate the legacy inline UI logic into versioned static JavaScript and stylesheets. Preserve confirmation prompts, dialogs, notifications, support-ticket polling, filters, quota/progress indicators and offline retry.
- Build refreshed live-stream forms, library selections and attachment UI with DOM APIs instead of HTML interpolation. Dynamic stream-stop forms retain the session-bound CSRF token.
- No database migration, password reset, or cookie secret rotation. Existing `SECURITY_CSP_REPORT_ONLY=true` does not disable enforcement. The new `SECURITY_CSP_ENFORCE` setting defaults to `true`; only use `false` for isolated troubleshooting. See [SECURITY_UPGRADE.md](SECURITY_UPGRADE.md).

## v0.20.2 — Customer news alignment

Fix the desktop customer portal news banner alignment so its edges match the centered page content. Mobile layout, dismissal, and announcement visibility are unchanged. No configuration or database changes.

## v0.20.1 — Customer portal UI tidy-up

- Group customer password, two-factor authentication and notification controls under a collapsed-by-default Settings panel on Account, preserving the existing forms and actions.
- Give Watch History a bounded, keyboard-scrollable results area; keep filters, row counts and pagination outside the scroller.
- Add a shared top-right News icon with a dismissible current announcement and a link to all news. Dismissal persists per account in the browser; a new or edited announcement can be surfaced again. Critical announcements auto-expand globally; other severities auto-expand on Account and can be opened anywhere.
- Refresh portal and admin service-worker cache versions. No database migrations or new environment variables.

## v0.20.0 — Security hardening

- Central CSRF validation on unsafe application routes, including ordinary and generated HTML forms, JSON requests, ticket uploads and backup restore uploads.
- Optional authenticator-app two-factor authentication for administrators and customers. Scan a local QR code or enter the setup key, confirm a current code and retain eight single-use recovery codes. Enrolment, removal and recovery-code rotation revoke other sessions.
- Bounded login throttling per address, account and address/account pair for both login realms, plus security-setting reauthentication; rejected admitted sign-ins recorded in Audit Log without credentials or raw IP addresses.
- Secure-cookie configuration is passed through Docker Compose, including renewal of existing valid cookies without extending their signed expiry; HTTPS-only seed cookie when enabled.
- Disable FastAPI documentation endpoints by default, retain authenticated application APIs, add browser security headers and a report-only CSP for the existing inline frontend.
- Add explicit production credential validation, trusted-proxy configuration, security regression tests and dependency vulnerability scanning, with a scan required before publication. Upgrade python-multipart to 0.0.31 to address detected advisories.

See [SECURITY_UPGRADE.md](SECURITY_UPGRADE.md) for deployment, recovery, rollback and verification steps. The upgrade adds customer MFA columns and a local administrator security table automatically at startup. MFA is opt-in. Existing sessions remain valid unless their account's factor generation changes; an already-open form may need a refresh after upgrading.

## v0.19.6 — Customer portal privacy policy

- Replace the prominent account-dashboard analytics notice with a discreet **Privacy Policy** footer link on customer portal pages and the sign-in screen.
- Add a public, mobile-friendly privacy notice at `/portal/privacy`, available without signing in. It describes the application's account records, basic usage metrics, connected-service activity, support, notifications, cookies and security-related processing.
- Existing analytics, account access and retention behaviour are unchanged. Viewing the policy does not increment the portal's usage counters.
- The included notice describes the application rather than certifying a particular deployment's legal compliance. Operators should review it against their actual controller/contact details, legal bases, retention, hosting and integration arrangements before relying on it as their full privacy notice.

Upgrade by pulling and redeploying `ghcr.io/zeragonii/share-manager:0.19.6` (or `latest`). No database migration or new configuration is required.

## v0.19.5 — Administrator audit log viewer and versioned browser title

- Open **Audit Log** in the administrator sidebar or **View all activity** on the dashboard to browse existing PostgreSQL audit history.
- Search action, actor, target type/ID and details; filter by exact event type, actor, customer, inclusive UTC date range and page size. Customer filtering covers directly linked customer, payment, subscription and support-ticket audit events, including archived customer records.
- View timestamps (UTC), actors, targets and full details, newest first with stable server-side pagination. Download all matching records as CSV (not just the visible page); spreadsheet formula-like cells are escaped.
- The viewer and CSV endpoint are read-only and require administrator authentication. The customer portal is unchanged.
- Admin browser tabs now display **Share Manager - 0.19.5** using the running application's version, automatically updating on future releases.

Upgrade by pulling and redeploying `ghcr.io/zeragonii/share-manager:0.19.5` (or `latest`). Existing audit rows are immediately available; no database migration or new configuration is required.

## v0.19.4 — Bulk account credit grants

On **Customers**, select individual customers, **Select visible**, or **Select all customers**, then choose:

- **Grant account credits** gives every selected non-archived customer the same positive whole-number amount, even if no billing tier is assigned.
- **Grant one month's worth of credits** uses each customer's currently assigned billing tier redemption cost for one calendar month. Customers without a redeemable tier are skipped.
- Enter a reason, review the estimated recipient count and total credits, then confirm. The server recalculates monthly costs and reports actual awards and skips.
- Grants use the existing account-credit ledger and individual audit logs. They do not change subscription dates, payments, revenue or referral-earned statistics. Customers redeem credits normally in their portal.

Upgrade by pulling and redeploying `ghcr.io/zeragonii/share-manager:0.19.4` (or `latest`). No database migration or new configuration is required.

## v0.19.3 — Unified Plex & Jellyfin customer onboarding

Enable **Integrations → Jellyfin → Automatic Jellyfin account provisioning** to create eligible missing Jellyfin accounts through the existing customer reconciliation engine.

- The Customers page changes its onboarding action to **Onboard Plex & Jellyfin customer** when provisioning is enabled. Create the customer, assign a billing tier and send the Plex invitation while also provisioning and linking a Jellyfin account if the package contains mapped Jellyfin libraries.
- Existing active or grace customers with mapped Jellyfin libraries are also checked on the normal billing cadence (15 minutes by default). Archived, suspended, cancelled, exempt and already-linked customers are excluded from new account creation.
- Existing Jellyfin usernames are never automatically claimed or overwritten. Resolve collisions by explicitly linking the existing account.
- Both automatic provisioning and manual **Create missing Jellyfin users** now use unique randomly generated temporary passwords instead of the old shared default password. The password is encrypted at rest using the existing persistent `APP_SECRET`.
- Newly created accounts are linked by their returned Jellyfin ID and their package library permissions are immediately reconciled and verified. If verification fails, the linked account is retained for retry on subsequent billing cycles; its password remains withheld until verification succeeds.
- Under **Integrations → Jellyfin → Manage Jellyfin user links**, use **Reveal temporary password** to retrieve a verified account's credentials, deliver them securely to the customer and then acknowledge to erase the encrypted copy. Customers should change their temporary password promptly.
- Automatic provisioning starts disabled on upgrade. Enable it only after checking package library mappings and existing customer links. It is independent of the unlinked-user access enforcement introduced in v0.19.2.

### Upgrade

Take a database backup and pull/redeploy `ghcr.io/zeragonii/share-manager:0.19.3` (or `latest`). The startup migration adds three columns for the opt-in setting, encrypted temporary credentials and pending verification. No manual SQL or new environment variables are required; retain a strong, stable `APP_SECRET`.

## v0.19.2 — Customer bulk selection & Jellyfin access enforcement

### Customer management

- **Select all customers** is now available directly on the Customers page without selecting an individual customer first. It selects every non-archived customer, including those hidden by search or filters, and opens the existing bulk-action bar.
- **Select visible** remains available for filtered groups; **Clear** resets the selection. The bulk archive confirmation now includes the selected customer count. Existing eligibility checks and entitlement rules are unchanged.

### Jellyfin access enforcement

Under **Integrations → Jellyfin → Unlinked user access enforcement**, choose **Enforce now** for a one-off cleanup or **Enable automatic enforcement** to clean up immediately and repeat on every billing cycle (15 minutes by default).

- Every live Jellyfin user without a stored Share Manager customer link loses all library access, including users not previously imported. Jellyfin administrators and linked accounts (including exempt customers) are excluded from this cleanup.
- Only library permissions are changed and verified; user accounts, passwords, watch history and other policy fields are preserved. Successful changes and individual failures are recorded in the audit log.
- Linking a user to an eligible customer applies the existing package entitlement rules. Disabling automatic enforcement stops future sweeps but does not restore removed library access.
- Automatic enforcement is **disabled by default** on upgrade. Verify existing customer links before enabling it.

### Upgrade

Take your normal database backup, then pull and redeploy `ghcr.io/zeragonii/share-manager:0.19.2` (or `latest`). The existing startup migration adds the opt-in Jellyfin setting automatically; no manual SQL or new environment variables are required.

## v0.19.1 — Admin billing notification fix

Admin Web Push and notification integrations now identify the affected customer in billing alert titles, using the portal username, Plex username or customer name. Customer-facing notifications are unchanged. Redeploy the latest image (or pin `0.19.1`); no manual migration or configuration changes are needed.

## v0.19.0 — NEXA IPTV Phase 5: paid new-account provisioning and rollout

**Available in Integrations → NEXA IPTV → Create new IPTV accounts.** Phase 5 supports username/password IPTV lines and MAG/MAC accounts, with a specific channel Template Studio selection per new customer. It uses existing Share Manager Package mappings (6 months for monthly, 12 months for yearly), and NEXA remains authoritative for account ID and actual expiry (Unix seconds). No existing customer accounts or subscriptions are modified during installation.

### Onboarding a new customer

1. Create or select an active Share Manager customer and assign one of your existing Packages that has a valid NEXA IPTV entitlement. A customer who already has a linked NEXA line cannot provision a second one through this flow; use the linked account.
2. Go to **Integrations → NEXA IPTV → Create new IPTV accounts**. Select the customer, which loads their configured provider product, billing duration and NEXA reseller balance.
3. Choose **username/password** (enter only the username) or **MAG** (enter only the MAC). Choose this customer's channel template; their Package's default template is preselected if available. NEXA generates passwords for new username accounts.
4. Choose **Wait for the next qualifying payment** to stage an approved request. This does **not** create an account, spend credits or replay historical payments. A *newly applied* Share Manager payment will release the staged request, which the separate worker then executes.
5. Alternatively choose **Queue creation now** for an explicitly approved paid purchase. A previously applied, unvoided payment covering the active subscription is required unless you explicitly tick the additional **unpaid purchase override**. All flows require separate credit-spend consent; mere customer creation, Package assignment or receipt of a ledger-only payment does not call NEXA.
6. Optionally approve **Arm future renewals** on the new account. Only after creation succeeds does this enable Phase 3's existing paid renewal policy; it does not replay the payment that created the account.
7. Once the worker receives a verified NEXA creation response, the new account appears in **Linked IPTV accounts**, including NEXA's real expiry and applied template snapshot. For username accounts, use the **Reveal new account password** button in the admin interface. Give the password securely to the customer and acknowledge to delete the encrypted copy. MAG accounts have no generated login password to deliver.

### Charge and retry safety

- Each explicitly approved creation is stored as an immutable, persistent request containing the account type, username/MAC, provider product, months, template ID and unique idempotency key. A retry after timeout/restart always sends **the same body and the same idempotency key**. Never submit another order to recover an uncertain request.
- Before the first POST, the worker rechecks current billing/Package approval, provider package account-type permissions and Template Studio availability. It also looks up the requested username/MAC to prevent accidentally buying an already-existing provider account.
- The provider's response is validated for account identity, type, expiry, credits and (for username lines) newly generated password. The NEXA account link, initial password encryption, applied template confirmation and successful job state are committed together.
- Manual **Cancel unsent** is offered only before any POST might have occurred. If NEXA could already have charged the request, the only safe follow-up is a same-key retry or provider-side manual investigation.
- Credit-spending requests never run merely from application startup, account import, the monitoring scanner, Portal signup or a historic payment. Phase 4 flags provisioning failures and new credentials awaiting administrator delivery.
- The API's template snapshot is applied at new-account creation only. Existing account template edits still require the NEXA portal.
- A **strong and stable APP_SECRET** encrypts new credentials at rest. Never rotate it without planning to re-enter API keys and securely recover any encrypted passwords.
- On existing deployments, the app's startup migration adds three nullable credential columns to \`nexa_accounts\` and creates the new \`nexa_provision_jobs\` table. **No manual SQL or extra environment variables** are required.

Deployment: take your usual Share Manager DB backup, then pull/redeploy \`ghcr.io/zeragonii/share-manager:latest\` (or pin \`0.19.0\`). Before going live, test one new username and one new MAG account using your own NEXA reseller account, as automated tests use a fake provider and never spend real credits.

## v0.18.0 — NEXA IPTV Phase 4: monitoring, credits and manual actions

Phase 4 adds a **read-only NEXA operations dashboard** under **Integrations → NEXA IPTV → IPTV monitoring, alerts & credits**. It requires no new environment variables, no manual SQL migration and no changes to your existing customer subscriptions. The existing startup routine creates three additive tables for provider polling, monitoring settings and durable action items.

- **Read-only periodic checks:** A new background worker polls at most four linked NEXA accounts every five minutes, with a configurable minimum time between checks of each account (default six hours). Package/credit discovery is refreshed at most every six hours. Manually refreshing also limits calls to the provider and never sends an extension request. All actual NEXA expiry dates come from API responses, never local time arithmetic.
- **At-risk customers:** Detect expired/expiring NEXA accounts, overdue Share Manager payment coverage, billing past grace, provider expiry before customer paid-through, blocked/disabled provider lines, stale or failing account lookups, unmapped Packages and invalidated automation approval.
- **Extension monitoring:** Highlight provider extension jobs in manual-review state, repeated retries, completed jobs with coverage warnings and credentials rotated by NEXA.
- **Credits:** Show last-known provider balance, a configurable low-credit threshold (default 12), and an **informational** 30-day/90-day estimate of credits that would be required if each armed customer makes their next future payment. Only one prospective payment per account is forecast, and unknown package prices are marked unknown. Forecasting never authorises purchases.
- **Manual action queue:** Durable deduplicated issues with severity, acknowledgement, resolution notes and audit trail. Issues are automatically closed when fixed and reopen if a manually resolved issue still exists at the next check. Critical escalations reopen acknowledged issues.
- **Admin alerts:** Register NEXA-specific notification event types (overdue payment, expiry/coverage, failed extension, low credits, password rotation, general attention). New/escalated issues are dispatched using Share Manager's existing notification integrations and admin Web Push, respecting event subscriptions. For existing Discord/HA/webhook endpoints, explicitly enable the new NEXA events in the endpoint event filters if you want them delivered. Notifications are capped at four newly observed conditions per scan to avoid flooding.

**Operational safety:** Phase 4 itself never creates NEXA accounts, changes customer templates, suspends IPTV, queues renewals or spends credits. The existing Phase 3 payment-backed extension worker is unchanged. A low balance or imminent expiry can only notify an administrator; no automatic provider action is taken. Normal Portainer pull/redeploy suffices after taking your usual backup.

## v0.17.0 — NEXA IPTV Phase 3: payment-backed renewal engine

Phase 3 adds a **durable, explicitly approved** extension engine to the linked NEXA accounts from Phase 2. Every existing account remains disarmed after upgrading; linking, package selection, template selection and arming an account **never** trigger a purchase or replay historical payments.

### One-time configuration

1. Make a database backup and deploy the new container using the existing Portainer pull/redeploy flow. Two additive tables/columns are created by the existing startup migration; no manual SQL or new environment variables are required. Retain the same stable \`APP_SECRET\` so encrypted NEXA keys and rotated passwords remain readable.
2. Under **Packages → Integration entitlements → NEXA IPTV**, verify each package maps to the intended six-month product for monthly billing or twelve-month product for yearly billing. NEXA's 4K products without a six-month option must *not* be assigned to monthly billing. Product selection can modify channel entitlements and connection limits.
3. Under **Integrations → NEXA IPTV → Manage existing IPTV accounts**, verify each account's current provider package mapping. For each account, explicitly tick the credit-spend approval and select **Verify & arm paid extensions**. Arming performs read-only provider checks, captures the approved package and leaves all historical payments untouched.
4. On the **next newly recorded, applied payment**, Share Manager inserts a pending extension job in the same DB transaction as the payment. Its worker checks the live NEXA expiry before sending a chargeable request: if the provider already covers the paid-through date, it skips the extension without spending credits. Monthly = 6 months, yearly = 12. No chargeable POST occurs on account linking or arming (arming performs read-only verification). Recording a new payment only queues a job; a separate worker makes the provider calls.
5. Inspect each account's extension history and outcome on the linked accounts page. Use the per-account switch to stop further extension calls. Any completed credit purchase is irreversible; editing or voiding a payment later cannot refund NEXA. For a review state, investigate and use **Retry original request** to reuse the identical saved account/product/months/idempotency key rather than create another charge.

### Important safety properties

- Only newly applied payments on currently assigned, active subscriptions can authorise a paid extension. Ledger-only entries, archive/exempt records, disabled accounts, changed mappings, expired paid coverage and voided payments cannot send a purchase. An external billing notification never triggers a purchase.
- Provider account ID, product, duration and idempotency key are stored immutably per job. A timeout or worker restart retries with the original key and body, preventing duplicate charges. Database row locks and leases avoid concurrent submissions for one account.
- The worker always reads live NEXA expiry before the *first* paid POST and persists provider-returned expiries after a successful extension, rather than calculating them. If prepaid Share Manager coverage exceeds a single six/twelve-month extension, it flags a manual follow-up rather than silently buying extra time.
- NEXA extensions preserve the existing Template Studio preferences. Account template fields are not sent with extensions.
- A provider-generated replacement password is encrypted using the existing app secret and displayed only through an admin-only, no-cache explicit reveal action. After delivering the new credentials, acknowledge to remove the stored encrypted copy. If NEXA reports a changed password without returning it, the job is flagged for manual provider review.
- Linked accounts with charge history cannot be unlinked, protecting the payment-to-provider audit trail. Disarm them instead.
- Phase 4 (overdue monitoring, notifications and low-credit forecasting) remains separate. Phase 3 shows the extension ledger and manual-review reasons in the admin UI.

## v0.16.0 — NEXA IPTV integration, Phase 2 (read-only account linking)

- Existing Share Manager **Packages** now have an opt-in NEXA entitlement mapping under **Packages → Integration entitlements → NEXA IPTV**. Map the six-month product for monthly tiers, the twelve-month product for yearly tiers, and a default channel template for future account creation. All IDs are checked against the live NEXA catalogue; unsupported durations cannot be selected.
- **Integrations → NEXA IPTV → Manage existing IPTV accounts** lets an administrator link existing reseller-owned username or MAG accounts to a Share Manager customer. Lookup retrieves the provider's immutable account ID, status and actual Unix-seconds expiry. Accounts are refreshed individually, on demand.
- Existing-account package selections are **administrator-recorded**, because the NEXA lookup API does not report an installed package ID. Likewise, desired templates are local selections: NEXA cannot report or change the template on an existing account. An explicit manual-confirmation action records that an administrator checked/applied the desired template through NEXA's portal; it is never described as API-verified.
- Every linked account starts with \`automation_enabled=False\`. No provider extensions, account creation, account changes, payment hooks or automatic scans have been introduced. Existing Plex/Jellyfin entitlements, billing, package pricing and expiry dates are unchanged.
- Two additive PostgreSQL tables (\`nexa_accounts\`, \`nexa_package_policies\`) are created by the existing startup database initialisation. **No manual SQL command or additional environment variables are required.** Make an ordinary database backup before upgrading, and ensure \`APP_SECRET\` stays unchanged.

Phase 3 will add explicitly armed billing-triggered renewal jobs. Enabling a Package mapping in Phase 2 does not itself authorise NEXA credit spending.

## v0.15.0 — NEXA IPTV integration, Phase 1 (read-only)

NEXA reseller API support is available under **Integrations → NEXA IPTV**. An admin can save and verify a Bearer API key, browse live provider packages, credit balance and Template Studio templates, and look up a reseller-owned IPTV account by exact username or MAG MAC address. Account lookup displays the provider's actual \`exp_date\` (Unix seconds, formatted in UTC) without changing provider data.

The API key is encrypted at rest using a key derived from the application's persistent \`APP_SECRET\`; a strong, stable \`APP_SECRET\` must be configured before NEXA can be connected. Rotating \`APP_SECRET\` requires re-entering the NEXA API key. NEXA's endpoint is fixed to HTTPS and the new client exposes only GET methods. The integration starts disabled for Package entitlements, and this release has **no NEXA account creation, extensions, billing hooks or automatic actions**. Existing customers, packages, Plex/Jellyfin access and payment records are untouched.

To configure: update the container normally, open **Integrations → NEXA IPTV**, paste your NEXA API key and use **Save & test connection**. There is no database migration command or new environment variable provided \`APP_SECRET\` is already configured correctly.

## Plex soft suspension (v0.14.2)

Per Plex server, choose an empty placeholder library and a retention in calendar months under Integrations → Plex. Active/grace shares keep their package libraries. Suspended customers with existing accepted shares retain only the placeholder until retention expiry, then have their server share removed. Existing Tautulli suspended-stream enforcement remains active. 0 months means retain indefinitely. Older suspended customers with no recorded timestamp are not invited back.

## v0.13.4c — Collapsible Integrations dashboard

- Every major Integrations category (Plex, Jellyfin, Requests/Seerr, Tautulli, Notifications, notification deliveries) is collapsed by default on desktop and mobile.
- Section headers retain concise counts or connection statuses. Existing forms, actions, nested details, and searchable Jellyfin links remain inside their sections.
- Replaces the old mobile-only Tautulli toggle with the same cross-device section mechanism. No migration or integration behaviour changes.

## v0.13.4b — Collapsible Jellyfin account linking

- Collapses the Jellyfin user-discovery/linking panel by default on Integrations, keeping the connection settings visible.
- The collapsed header shows discovered and linked account counts.
- Expanding restores the existing searchable customer picker, manual linking and refresh actions unchanged.
- UI-only release; no database migration or change to Jellyfin API/authentication, Plex, Seerr or billing.

## v0.13.4a — Jellyfin API authentication hotfix

- Use `Authorization: MediaBrowser Token="…"` for Jellyfin API requests instead of the legacy `X-Emby-Token` header.
- Retain read-only discovery, identity linking, and existing database structure unchanged.

## v0.13.4 — Jellyfin user discovery and manual identity linking

- Configure/test a Jellyfin server with an API key (read-only `/Users` call).
- Discover Jellyfin accounts and persist their stable Jellyfin IDs and administrative/disabled indicators.
- Search existing Share Manager customers by name, email, Plex username or portal username; explicitly link/unlink accounts.
- No Jellyfin write API calls, entitlement changes, stream-control changes, automatic customer creation or billing changes.
- Existing links are preserved when user discovery refreshes. One Jellyfin account per customer in this initial version.

## v0.13.3a — Suspended Playback Enforcement

Adds optional Seerr request-permission enforcement for accounts that are not currently valid Share Manager Plex customers, with automatic permission restoration.
Seerr package quota semantics now use `-1` for an unmanaged quota, `0` for a hard request block, and positive values for rolling quotas. Existing `0 = unlimited` package values are migrated to `-1` once on upgrade so current customers are not accidentally blocked. Hard zero limits are enforced through Seerr's media-specific request permissions because Seerr itself interprets a numeric quota of `0` as unlimited.

## v0.13.2 — Package Management UI Refresh

Package administration has been reorganised into full-width, clearly separated sections for package settings, billing tiers, and integration entitlements. Billing tiers now use compact summary cards with expandable create/edit panels, while integration entitlements use collapsible cards with a responsive Plex library grid. This release is UI-only and does not change package, billing, entitlement, referral, or Seerr policy semantics.

## v0.13.1a — Seerr User Pagination Hotfix

Seerr user discovery now walks all paginated `/user` results instead of stopping at the first page. This fixes installations with more than Seerr's default page size and allows matching against the complete user list.

## v0.13.1 — Seerr Matching & Package UI

Share Manager can now manage Seerr users through their existing Plex-linked identity. Configure the Seerr URL and API key under Integrations, then define request quotas on Packages. Movie limits count movie requests; TV limits count requested seasons. When several assigned Packages define a Seerr policy, the highest policy priority wins. Quota reconciliation can run automatically every 15 minutes, while customers see their current quota usage on the portal Account page.

## v0.12.0d — FAQ category picker fix

Admin FAQ category selection now uses a real visible selector backed by categories already present in FAQ entries, alongside an editable field for creating new categories. This replaces the browser-dependent `datalist` behavior from 0.12.0c.

## v0.12.0c — FAQ category suggestions

FAQ category fields now suggest categories already in use while remaining free-text, so administrators can reuse existing categories or create new ones without a separate category-management system.

# Share Manager

> Current release: **0.13.3a — Suspended Playback Enforcement**



Share Manager is a Dockerised subscription, payment and entitlement manager. Plex is the first entitlement integration; the core model is intentionally integration-agnostic.


## v0.12.0a — Portal service-aware UI cleanup

Customer portal Plex controls are now capability-aware: Activity, Plex account details and concurrent-stream information are shown only when an assigned Package contains a Plex library entitlement. Billing History is labelled **Payment History** to distinguish it from Plex watch history.

## v0.12.0 — Customer FAQ / Knowledge Base

Admins can publish FAQ entries globally or target them to one or more Packages. Portal customers receive only published FAQs that are global or match a currently assigned Package; active, grace and suspended assignments qualify while cancelled history does not. FAQs support categories, ordering, drafts, safe lightweight formatting, accordion presentation and local search.

## v0.11.1a — Referrals favicon hotfix

The customer Referrals page now uses the same favicon and Apple touch icon metadata as the rest of the portal.

## v0.11.1 — Unified Account Credits

Share Manager now uses one account-credit ledger for referral rewards and administrator goodwill/manual grants. New complimentary-access grants are retired; historical complimentary records remain visible read-only. Admin grants require a reason and use the same tier-specific one-calendar-month redemption engine as referral credits.

## v0.10.4b

News banner visibility is severity-aware: Info, Advisory and Warning announcements are shown on the customer Account page, while Critical announcements follow the customer throughout the portal.

## v0.10.3 — Mobile UI consistency pass

- Standardised mobile button heights, padding, typography and corner radii across admin and customer PWAs.
- Normalised text inputs, selects and textareas to consistent 44px touch targets and mobile-safe font sizing.
- Aligned card padding, vertical rhythm, headings, badges/status pills, action rows and empty states.
- Unified the visual treatment of mobile collapsible controls without changing their behaviour.
- Normalised customer/admin bottom-navigation hit areas and label alignment.
- Kept intentionally compact utility controls compact and left desktop layouts unchanged.


## v0.10.2 — Requests Platform integration

- Added a generic **Requests platform** integration for Seerr or any HTTP/HTTPS content-request service.
- Admins can configure an enable switch, friendly name, external URL and customer-facing button label.
- Desktop customer portal navigation shows **Request** in the left sidebar when enabled.
- Mobile keeps the existing four-button bottom navigation and instead shows a prominent request card on the Account page.
- Request links open the configured external service without changing Share Manager session state.
- Disabled or unconfigured integrations are hidden from the customer portal.


## v0.10.1 — Live Ticket Updates

- Open admin and customer ticket conversations poll for new replies every 5 seconds while the page is visible.
- Only messages newer than the last rendered message ID are returned, keeping polling lightweight.
- Ticket status/priority metadata refreshes in place without resetting an in-progress reply.
- Admin Tickets navigation count refreshes every 10 seconds and subtly highlights when unread ticket activity exists.
- Polling pauses while the browser/PWA is hidden and catches up immediately when it becomes visible again.
- Customer live-update endpoints remain session/customer scoped and never expose internal notes.

## v0.5.2

Failed Plex updates now survive restarts and retry automatically using the customer's current access rules. Payment coverage edits and voids refresh only the affected customer's billing, preserving other customers' scheduled access updates. See [release notes](RELEASE_NOTES.md) for upgrade details, retry timing, and regression tests.

## v0.3.0 highlights

- Package and billing-tier management, including per-tier grace periods.
- Customer subscriptions with explicit start/current-period dates.
- Manual payment ledger with payment-received date, coverage attribution, and multi-period prepayments.
- Payment duration can be auto-calculated from amount ÷ tier price or manually overridden.
- Customer cards retain the responsive tile layout with aligned controls and client-side search/status filtering.
- Renewal semantics:
  - first/fully-lapsed payment starts coverage on the payment date;
  - early/on-time payments extend from the existing expiry;
  - payments during grace also extend from the previous expiry, so grace does not create free days.
- Automatic `active -> grace -> suspended` billing state transitions.
- Applied payment automatically returns an overdue subscription to `active` and reconciles Plex access.
- Background billing check every 15 minutes by default, plus a manual **Run billing check** button.
- Existing v0.1 subscriptions with no expiry remain untouched until their billing dates are initialised.
- Existing Plex package/reconcile/exempt behavior retained.

## One-click Docker / Portainer

The stack contains the app and PostgreSQL. Persistent data lives in named Docker volumes.

Required environment values. In Portainer, add these under the stack's **Environment variables** section (the Compose file passes them into the app container):

```text
DB_PASSWORD=<strong-random-value>
APP_SECRET=<strong-random-value>
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<strong-password>
RECONCILE_ON_ASSIGN=true
BILLING_CHECK_INTERVAL_MINUTES=15
NOTIFICATION_DUE_SOON_DAYS=3
```

The container listens on port `8080`; map any free host port to it, e.g. `8088:8080`.

## Moving existing v0.1 users onto billing

Upgrading does **not** immediately suspend existing users. Old subscription rows have no `current_period_end`, so the billing engine skips them.

For each existing customer, open **Edit billing** and set the current period start and optionally the paid-through date. If paid-through is blank, Share Manager calculates it from the customer's tier. Once those dates exist, automated billing starts managing that subscription.

## Recording payments

An applied payment creates an immutable payment history row and advances the customer's current subscription by one or more billing periods.

- Leave **Billing periods** blank to calculate automatically from `amount / tier price` (for example, £30 on a £10 monthly tier buys 3 monthly periods).
- Enter **Billing periods** manually to override the calculation for discounts or special arrangements.
- Automatic calculation requires a whole-number multiple of the tier price; otherwise the UI asks for a manual period count rather than guessing.
- Untick **Apply to current subscription** when entering historical ledger data that should not alter current entitlement dates.

Payment-provider integrations can later feed this same payment model without changing the subscription engine.

## Complimentary access

v0.2.5 adds complimentary subscription credits for grandfathered users, donor recognition, goodwill extensions, and other non-cash access grants. On a managed customer card, choose **Grant complimentary access**, enter the number of billing periods and an optional reason. The current billing tier defines the period length (for example, three periods on a monthly tier grants three months; one period on an annual tier grants one year).

Complimentary access is deliberately separate from the payments ledger. Each grant records its period count, coverage start/end, reason, grant date and actor, without creating a fake £0 payment or inflating revenue. Grants made before expiry or during grace extend from the existing expiry; grants made after grace has elapsed start from the grant date. A grant reactivates the subscription and triggers Plex reconciliation when automation is enabled.


### v0.2.5
Customer cards now resolve their subscription centrally in Python instead of duplicating subscription-state filtering in the template. Complimentary access can also reactivate a customer on their most recent historical tier, so the Grant control is available for any customer with subscription history, not only customers whose current row happens to be in a specific live state.


## Manual access until override

Each subscription can optionally have a **Manual access until** date from the customer card's **Edit billing** modal. While that date is still in the future, the customer is guaranteed active access without altering their payment or complimentary-credit history. When the override date is reached, Share Manager automatically falls back to the normal paid-through and grace calculation. Payments recorded during the override continue to update normal billing coverage, so paid access can carry on afterwards without an administrator clearing the override.

## v0.2.8

- Added instant client-side customer search on the Customers page.
- Added status filters for All, Active, Grace, Suspended, Cancelled and Exempt customers, with live counts.
- Search and status filters can be combined without reloading the page.
- Replaced the long Payments customer dropdown with a searchable customer picker that matches names, email addresses and Plex usernames while retaining billing-period previews.

## v0.2.10 operations

### Payment maintenance
Payments now have an **Edit** action. Amount, receipt date, source, reference and note can be corrected without changing the access period that was already granted. Billing-period count can also be changed, but only when that payment is the latest coverage event on the subscription; Share Manager then recalculates the current coverage end.

**Delete payment** is audit-safe rather than destructive. Ledger-only payments can be voided immediately. An applied payment can only be voided when it is the latest coverage event; Share Manager rolls the subscription back to the preceding payment/complimentary-credit coverage and reruns billing/Plex reconciliation. Voided payments remain visible in history and are excluded from dashboard revenue totals.

### Customer history
Each customer tile now has a **History** button. The timeline combines subscription assignments, payments (including voided ones), complimentary credits and relevant customer/subscription/payment audit events.

### Database backups
The **Backups** page can generate and download a PostgreSQL custom-format dump from the live database. The application image includes PostgreSQL 17 client tools so its `pg_dump` version matches the bundled PostgreSQL 17 service.

A typical restore into the `sharemanager` database is:

```bash
pg_restore --clean --if-exists --no-owner -d sharemanager share-manager-YYYYMMDD-HHMMSS.dump
```

Stop the application container while restoring. The database backup contains Share Manager data, not your Portainer stack/environment variables, so keep a copy of those separately.


## v0.3.x notifications

Share Manager can route operational events to **Home Assistant**, **Discord**, or a **generic JSON webhook**. Notification integrations are configured under **Integrations → Notifications** and support per-endpoint event selection, a minimum severity filter, enable/disable controls, editing, deletion, and a **Send test** action. The page also shows the most recent delivery results.

Supported events in v0.3.0 are:

- `payment.received` (info)
- `customer.entered_grace` (warning)
- `customer.suspended` (critical)
- `customer.reactivated` (info)
- `subscription.due_soon` (warning)
- `plex.invite_sent` (info)
- `plex.reconcile_failed` (critical)
- `backup.created` (info)

`NOTIFICATION_DUE_SOON_DAYS` is now the default reminder offset used when creating/migrating notification destinations. In v0.3.1 each destination has its own **Due reminder days** schedule, for example `7,3,1,0` (seven, three and one day before renewal plus the due date). Reminder deliveries are de-duplicated per destination, subscription, expiry date and threshold, so the billing worker does not repeat the same reminder.

### Home Assistant

The Home Assistant adapter intentionally mirrors Uptime Kuma's native Home Assistant notifier. Configure the Home Assistant base URL and a long-lived access token. Share Manager POSTs to:

```text
<HA URL>/api/services/notify/<notification action>
```

The optional **Notification action** is the service name without the `notify.` prefix, for example `mobile_app_pixel_9`. If left blank, Share Manager uses `notify`, matching Kuma's default behaviour. The payload includes `title`, `message`, and an additional `data` object containing the Share Manager event name and severity.

### Generic webhook payload

Generic endpoints receive JSON containing `event`, `severity`, `title`, `message`, `data`, and `sent_at`. Discord endpoints use the standard Discord webhook endpoint. Webhook URLs and HA tokens should be treated as secrets; Share Manager masks webhook URLs in the UI and does not persist secret-bearing exception URLs in delivery errors.


## v0.3.1 staged notification rules

Each notification destination can independently configure renewal reminder offsets. Example:

```text
Home Assistant: 3,1,0
Discord:        7,3,1,0
```

`0` means the paid-through date itself. Grace and suspension alerts remain state-transition events: if those events are enabled for a destination, Share Manager sends them when the customer actually enters grace or becomes suspended. This provides a staged sequence such as 3-day warning → grace alert → suspension alert without repeated notifications every billing cycle.

The legacy `NOTIFICATION_DUE_SOON_DAYS` environment setting is retained as the default for new notification destinations and is copied into existing destinations during the v0.3.0 → v0.3.1 schema upgrade.

## New customer onboarding (v0.3.2)

The Customers page includes **Invite new Plex customer** for people who have never been synced before. The onboarding flow creates the customer and first subscription period, then reconciles the selected package immediately. If no accepted Plex share exists, Share Manager sends an invitation containing the package's mapped Plex libraries.

Fields include the customer name, contact email, Plex username/account email, billing tier, subscription start date, and notes. If the Plex identity field is blank, the contact email is used as the Plex invitation target. If both are supplied, the explicit Plex identity wins.

If the Plex invitation fails, the customer and subscription are retained and the error is shown in the UI. Correct the Plex identity if needed and use **Reconcile Plex** to retry. Packages without an enabled Plex library mapping are not offered in the onboarding selector.


## v0.3.3
- Added a mobile-friendly responsive UI with an off-canvas navigation drawer, improved phone/tablet spacing, touch-friendly stacked controls, and horizontal-scroll wrappers for wide tables without disrupting the desktop layout.


## v0.3.4
- Refined the mobile navigation into a dedicated top bar so the menu control no longer overlaps drawer branding.
- Added mobile-only compact customer summaries showing name, package/tier and status; tapping a summary expands the existing full customer controls. Desktop customer tiles are unchanged.


## v0.3.5
- Added a forward-looking Dashboard revenue forecast based on the current Active/Grace subscription distribution. It shows monthly-tier revenue, yearly-tier revenue, annualised total, and per-package breakdowns while excluding exempt/suspended/cancelled customers.


## v0.3.6
- Fixed a desktop Customers-page layout regression so each customer tile again behaves as a top/bottom flex layout, keeping summary content aligned at the top and action controls pinned to the bottom of equal-height cards.


## v0.3.7
- Added client-side customer sorting by effective access expiry, name, or status. Effective expiry prefers an active manual-access-until date, then grace-until, then paid-through; customers without a date sort last.


## v0.3.8
- Fixed the mobile hamburger icon so its bars render vertically.
- Tightened the mobile Dashboard with a two-column headline-stat grid and smaller stat cards.
- Added a native mobile revenue-package distribution layout, removing the need to horizontally scroll the desktop revenue table on phones.


## v0.3.9
- Added a client-side Package filter to the Customers page. Package filtering composes with status, text search and sorting, and the package list is generated from currently displayed customer assignments.


## v0.3.10
- Added an Edit customer modal beside Reconcile Plex. Friendly name, contact email, Plex username/email and notes can be updated without changing customer IDs, subscription history, payment history or package assignments. Changing Plex identity clears the cached numeric Plex user ID so future reconciliation safely resolves the new account.


## v0.4.0 — Disaster recovery

Share Manager 0.4 adds persistent scheduled backups and a restore pipeline.

### Backup schedule

The app checks for a missing daily automatic backup and creates one after the configured UTC hour. If the app was offline at the scheduled hour, it catches up after the next start instead of silently skipping the day.

Portainer/environment settings:

```env
SHARE_MANAGER_HOST_PATH=/path/on/independent/storage/share-manager
```

`SHARE_MANAGER_HOST_PATH` is mounted at `/share-manager` inside the app container; backups live in `/share-manager/backups` and ticket uploads in `/share-manager/attachments`. For genuine disaster recovery, put this on storage independent from the PostgreSQL volume (for example an Unraid SMB/CIFS location or another physical disk/server). The backup schedule and retention policy are configured from **Disaster Recovery → Backup automation** in the web UI.

Automatic retention uses one set of dump files and keeps the union of:
- the newest N daily restore points;
- one representative restore point from each of the newest N ISO weeks;
- one representative restore point from each of the newest N calendar months.

Manual backups and automatic pre-restore safety backups are not pruned automatically.

### Restore pipeline

The Backups page can restore either a stored backup or an uploaded `.dump`. A PostgreSQL dump is first validated with `pg_restore --list`. Immediately before the destructive restore, Share Manager creates a fresh safety backup of the current database. PostgreSQL sessions are disconnected and the dump is restored with `--clean --if-exists --no-owner --no-privileges --exit-on-error`.

After a successful restore, restart the Share Manager app container so all workers and connection pools start cleanly against the restored database.

The database backup does **not** contain Portainer environment variables, passwords, secrets, or the stack definition. Back up that deployment configuration separately.


## v0.4.1 — in-app backup automation settings
- Backup schedule, scheduler check interval, scheduled-backup enable/disable, and daily/weekly/monthly retention are now stored in PostgreSQL and editable on the Disaster Recovery page.
- Existing `BACKUP_SCHEDULE_HOUR`, `BACKUP_CHECK_INTERVAL_MINUTES`, and retention environment variables are retained only as first-run defaults for compatibility.
- `SHARE_MANAGER_HOST_PATH` remains a deployment/Compose setting because Docker must mount the host/NAS path before the application starts.
- Scheduler settings are re-read at runtime; changing the policy does not require an app restart (the check interval itself updates after the current sleep finishes).


## v0.4.2
- Polished the Disaster Recovery automation UI by grouping schedule and retention settings into aligned rows with consistent control heights and helper text, while keeping the existing backup behaviour unchanged.

## v0.5.0 — Tautulli customer intelligence
- Connect one Tautulli instance from Integrations using URL + API key.
- Cached historical sync for user matching, last streamed, latest title, 30-day plays/watch time, and lifetime plays/watch time.
- Configurable historical sync interval (5 minutes to 24 hours) and live refresh interval (10/15/30/60 seconds).
- Live `get_activity` heartbeat is served through Share Manager with a short shared server-side cache; browsers never call Tautulli directly.
- Customer cards show usage summaries and update to **Watching now** asynchronously without a page reload.
- Customer Activity filter: watching now, active 7/30 days, inactive 30/90 days, never streamed.
- Customer sorting adds last streamed / most active / least active.
- Dashboard Plex activity summary and live sessions panel.
- Customer History gains a detailed Plex activity panel.
- Notification events for sync failure, unmatched users, 90+ day inactivity, never-streamed customers, and suspended customers streaming.
- Tautulli is advisory only: usage never changes billing or entitlement state automatically.

### Tautulli setup
Open **Integrations → Tautulli** and enter the URL Share Manager can reach (for example `http://tautulli:8181` on a shared Docker network, or the Tautulli host/LAN URL) plus the Tautulli API key. Save, use **Test connection**, then **Sync now** for the initial customer match. No additional Docker environment variables are required.

Matching prefers the stored Plex numeric user ID and falls back to Plex username/email. Historical analytics are cached in PostgreSQL; the UI never waits for Tautulli during normal page loads. Live activity is fetched through Share Manager's `/api/tautulli/live` endpoint and is server-cached so multiple open browsers share one lightweight Tautulli `get_activity` sample per refresh interval.


## v0.5.1
- Moved the customer-card Tautulli usage/live activity summary out of the upper identity/billing content and into the package/control area so it stays visually anchored directly above the package selector. No Tautulli sync or heartbeat logic changed.

## v0.5.3 correctness and recovery hardening

v0.5.3 hardens the v0.5.2 review changes. Backup storage errors (including stale NFS/CIFS file handles) are shown cleanly in the Disaster Recovery UI; PostgreSQL restores are transactional and run in maintenance mode with post-restore schema verification; payment voids restore captured pre-payment state; pending Plex invitations follow current entitlement state; admin sessions expire server-side and are invalidated when credentials change; and release CI runs pytest before publishing.

For HTTPS deployments, set `SESSION_COOKIE_SECURE=true`. The backup mount itself is still controlled by Docker/Portainer through `SHARE_MANAGER_HOST_PATH`; if `/share-manager` reports a stale file handle, repair/remount the host storage and recreate/restart the app container before relying on backups again.


## v0.5.4 — PostgreSQL-only hardening

Share Manager now requires PostgreSQL at runtime. `DATABASE_URL` has no SQLite fallback and startup fails clearly if it is missing, malformed, or points to a non-PostgreSQL backend. Disaster Recovery accepts only PostgreSQL custom-format `.dump` files and uses `pg_dump`/`pg_restore` exclusively. SQLite may still appear in unit-test fixtures as a fast isolated SQLAlchemy test backend; it is not a supported deployment/runtime database.

## v0.5.5
- Desktop navigation sidebar now stays anchored to the viewport while main page content scrolls. Mobile off-canvas navigation is unchanged.


## v0.5.6 — Customer archiving
- Added reversible customer archiving so stale customers can be removed from the operational Customers view without deleting payments, subscriptions, credits, audit history, or Tautulli activity.
- Customers must be Cancelled before they can be archived, preventing active Plex access from being hidden accidentally.
- Added an Archived customers view with History, Edit, and Restore controls.
- Archived customers are excluded from dashboard operational counts, revenue forecasts, billing processing, payment-entry customer selection, Tautulli matching, and Tautulli dashboard aggregates.

## v0.5.7 — customer bulk actions
The Customers page supports multi-select with Select visible / Clear selection controls. Bulk actions include status changes, package/tier changes with an explicit billing start date, Plex reconciliation, and safe archive/remove. Bulk operations preserve the same entitlement rules as individual operations; archive skips customers that are not Cancelled and non-exempt.


## v0.5.8 — bulk action performance
- Bulk status and package changes no longer wait for sequential Plex API calls.
- Bulk manual Reconcile Plex queues durable work and returns immediately.
- Added a dedicated 5-second Plex reconciliation queue worker.
- Queued work stores identities only and recalculates the latest desired entitlement at execution time.
- Fresh operator changes reset any existing retry backoff so they are picked up promptly, while failures continue to use the existing exponential retry policy.
- Bulk archive remains synchronous because it is database-only.


## v0.5.9
- Archived-customer onboarding recovery: Invite new Plex customer now detects archived identity/email matches and offers to restore the existing historical record instead of returning a generic duplicate error.
- Added Restore & reassign package, preserving the customer ID/history while creating a fresh subscription using the originally selected tier/start date and reconciling Plex access.
- The stored archived Plex identity is deliberately preserved; identity changes remain an explicit Edit customer operation.


## v0.6.0 — Concurrent Stream Enforcement
- Billing tiers now define a concurrent stream limit; `0` means unlimited and existing tiers migrate to `1`.
- Tautulli live activity drives server-side enforcement even when no browser is open.
- An over-limit customer must be observed in two distinct live samples before enforcement, preventing transient session flapping from killing playback.
- Newest excess sessions are terminated first; billing-exempt customers remain subject to fair-use stream limits.
- Unmatched/admin Tautulli sessions are never automatically terminated.
- Optional `stream.limit_enforced` and `stream.limit_enforcement_failed` notification events are available through the existing notification adapters.
- Dedicated Stream Limits history and per-customer enforcement history preserve successful and failed termination attempts.

## v0.7.0 — PWA foundation
Share Manager now ships as an installable Progressive Web App when served over HTTPS. The manifest provides standard and Android maskable icons, standalone display mode, launcher shortcuts, theme metadata, Apple touch icon support and favicons. A root-scoped service worker caches static assets only; authenticated application pages remain network-first and fall back to a dedicated unreachable page instead of presenting stale customer/billing data. Reverse-proxy HTTPS is required for normal production PWA installation.


## v0.7.1 — Mobile quick navigation
- Added a persistent mobile bottom navigation bar for Dashboard, Customers, and Payments.
- Added current-page highlighting to both the bottom navigation and sidebar drawer.
- Added safe-area-aware bottom spacing so navigation does not cover page controls on installed PWAs or gesture-navigation devices.
- Kept all secondary areas in the existing hamburger drawer.
- Bumped the PWA service-worker cache version so updated navigation/CSS replaces the 0.7.0 shell cleanly.

### v0.7.2 mobile Dashboard
The installed PWA Dashboard uses a denser phone-first presentation: compact primary stats, collapsible package distribution and secondary Plex analytics, portrait-friendly live session rows, and collapsible recent activity. Desktop presentation remains unchanged.

## v0.7.3 — Customers phone-first
- Added a mobile filter/sort bottom sheet so package, activity, sort and status controls no longer consume the main Customers viewport.
- Added an active-filter count and one-tap reset/done controls.
- Tightened compact customer rows and made live Watching now state more prominent.
- Increased mobile selection touch targets and selected-card feedback.
- Reworked the bulk-action tray into a phone-friendly fixed panel above the PWA bottom navigation.


## v0.7.5
- Stream Limits mobile-first UI: compact stats, quick date filters, collapsible filter panel, mobile enforcement cards, clearer success/failure presentation, tappable customers, and no horizontal scrolling.


## v0.7.5a
- Fixed Stream Limits filtering when `All customers` submits an empty `customer_id`; blank values now mean no customer filter instead of triggering FastAPI integer validation.
- Invalid non-numeric customer filter values now redirect safely back to the unfiltered Stream Limits page.


## v0.7.6
- Phone-first Backups and Integrations pass: compact DR status/settings, mobile backup cards, touch-friendly restore controls, denser Plex/Tautulli/notification integration cards, and mobile notification-delivery cards without horizontal scrolling. Desktop behavior remains unchanged.

## v0.8.0 — Customer portal foundation
- Customer portal access is opt-in per customer from Edit customer.
- Portal usernames default from Plex identity and can be edited before enablement.
- A cryptographically generated 12-character alphanumeric temporary password is supplied by default and stored only as a bcrypt hash.
- Temporary passwords are shown only once after enable/reset; admins can reset but cannot retrieve existing passwords.
- Portal sessions are separate from administrator sessions and are invalidated on password reset, portal disable, and customer cancellation.
- Customer portal login is rate-limited and uses the same Secure/HttpOnly session policy as the administrator UI.
- The initial read-only portal dashboard shows package, tier, price, access state, paid-through/grace dates, stream allowance, Plex identity, and contact email.
- Activity, enforcement history, and payment/subscription history are intentionally reserved for later 0.8.x releases.


### 0.8.0 build compatibility fix
Pinned `bcrypt==4.0.1` alongside Passlib 1.7.4. Newer bcrypt releases are incompatible with Passlib 1.7.4's backend self-test on Python 3.12 and can fail before hashing otherwise-valid portal passwords.


## v0.8.1 — Customer activity
- Added a read-only customer Activity portal page backed by the existing cached Tautulli analytics.
- Customers can see last streamed/title, 30-day and lifetime watch time/play counts, current stream allowance, live sessions, and their own recent stream-limit enforcement history.
- Live sessions refresh asynchronously using the configured Tautulli live interval.
- Customers can stop only their own currently active Plex sessions. Ownership is re-verified server-side against a fresh Tautulli activity response before termination; arbitrary session keys cannot be used to stop another customer's playback.
- Customer-initiated stops are recorded in the admin audit log but are not counted as stream-limit enforcement events.

## v0.8.2 — Customer financial & subscription history
The customer portal now includes a read-only History area. Authenticated customers can review their own recorded payments, complimentary access grants, and package/subscription history. Payment notes, external references, administrator audit entries, reconciliation details, and other internal-only operational data remain private. Reversed payments are shown transparently but excluded from completed-payment and lifetime-paid totals.

### Customer portal UX (v0.8.3)
The customer portal uses a left navigation rail on desktop and a bottom navigation bar on mobile. It has its own PWA manifest at `/portal/manifest.webmanifest` and service worker at `/portal/service-worker.js`, allowing customers to install the portal with `/portal` as its start URL. Customers can also change their own portal password from Account; doing so revokes other portal sessions while issuing a fresh session to the current browser.


## v0.8.4 — Detailed watch history
- Added PostgreSQL-cached Tautulli viewing-history rows per customer.
- First detailed sync backfills up to 500 recent rows per matched user; later syncs refresh the newest 100 rows to stay lightweight.
- Customer Activity now exposes title, watched date/time, library, device/player, platform, media type and playback duration.
- Added customer-scoped filters for title search, device, library, media type and date range.
- Portal queries always derive customer ownership from the authenticated portal session; watch history cannot be queried for another customer.


## v0.8.5 — Full asynchronous Tautulli history backfill
- Replaces the 500-row initial watch-history cap with a resumable full-history backfill for every matched, non-archived customer.
- Backfill runs independently of normal Tautulli analytics sync in 500-row pages, so Sync Now and portal requests remain responsive.
- History is imported oldest-first to keep pagination stable while new plays continue to arrive; normal syncs continue refreshing the newest 100 rows.
- Backfill checkpoints and totals are persisted per customer, allowing imports to resume after container restarts or temporary Tautulli failures.
- Integrations now shows live backfill progress, cached row counts, customer completion counts, and the latest backfill error.


## v0.8.5a
- Fixed the desktop customer-portal watch-history filter layout so the controls stay within the Activity card. Search/device/library/type remain on the first row, while date range and Reset/Apply actions align cleanly on the second row. No sync or filtering logic changed.

## v0.8.5c
- Detailed portal watch history now uses server-side pagination with 10 rows by default and selectable 10/25/50 row page sizes.
- Existing device/library/type/title/date filters are preserved across pages.
- Watch-history metadata cards now reserve consistent Library, Device, Platform and Playback positions; browser players such as Chrome are normalized to Platform: Web.


### v0.8.5c library history hotfix
Detailed Tautulli watch history now resolves library names by syncing history per Plex library section. Existing cached history with missing library names is repaired asynchronously by the resumable full-history worker.

## v0.8.5d

### Force full Tautulli history rebuild
Integrations → Tautulli now includes **Force full re-sync**. Use it when cached detailed watch history needs to be rebuilt after parser/library-resolution changes. It clears only the local watch-history cache and its backfill checkpoints; all customer, billing and stream-limit data remains intact. The normal asynchronous backfill worker then reconstructs the full history from Tautulli.

## v0.8.5e backfill progress semantics

Tautulli full-history totals are discovered per customer/library checkpoint. While any checkpoint total is still unknown, the UI reports cached rows and the number of library histories measured, and does not present the partial sum as a final denominator. Once all checkpoint totals are known, the UI switches to processed/total progress and an overall percentage.

## v0.9.0a — Mobile Watch History Filters

On customer portal screens up to 700px wide, Watch History filters now live behind a compact collapsible **Filters** control. All filter fields and actions stack vertically at full width, preventing overlap on narrow PWA/browser layouts. Active filters reopen the panel automatically after applying them. Desktop filtering is unchanged.

## v0.9.0 — Notification Platform

Share Manager now has a first-class notification event layer and native PWA Web Push support.

- Every notification is recorded as a canonical `notification_events` row before delivery.
- Existing Home Assistant, Discord and generic webhook integrations continue to use the same event definitions and delivery ledger.
- Admin browsers/PWAs can subscribe to Web Push from **Integrations → Notifications**.
- Customer portal users can enable Web Push from **Account → Notifications**, choose which customer-facing events they want, disable the current device, and send themselves a test notification.
- VAPID keys are generated automatically on first use and persisted in PostgreSQL; changing/removing them would invalidate existing browser subscriptions.
- Push subscriptions are stored per device. HTTP 404/410 responses automatically disable stale subscriptions.
- Push notification clicks deep-link into the relevant Share Manager or customer portal page.
- Customer pushes are restricted to customer-safe events and to the customer targeted by the event.
- Notification deliveries now record channel and recipient metadata for troubleshooting.

Web Push requires HTTPS (or localhost) and browser/OS notification permission. The existing Cloudflare/NPM HTTPS deployment is suitable; the customer portal service worker remains scoped to `/portal`.


## v0.9.1a — Mobile Watch-History Spacing

Tiny customer-portal UX hotfix adding consistent spacing beneath the collapsed Watch History Filters control on mobile. Desktop and expanded filter layouts are unchanged.

## v0.9.1 — Critical Customer Broadcasts

Administrators can send critical service announcements from **Integrations → Notifications** to all eligible customer Web Push subscriptions. The broadcast composer shows the current customer/device audience, accepts a title/message and customer-portal destination, and requires confirmation before sending.

Critical broadcasts are deliberately different from ordinary customer events: they ignore per-category event preferences but still respect the customer's master **Allow push notifications** setting. Archived, Cancelled or portal-disabled customers are never included. Broadcast events and every device delivery remain visible in the normal notification event/delivery audit trail.


## v0.9.2 — Admin Push Preferences & Mobile Tautulli Polish

Admin Web Push can now be filtered by event category from Integrations → Notifications. Upgrades preserve the previous all-events behavior until preferences are changed. On mobile, the Tautulli integration body is collapsible to reduce vertical space while the desktop layout remains expanded.

## Notification operations (v0.9.3)

The notification platform supports immediate and scheduled critical customer broadcasts, automatic retry/backoff for transient Web Push and integration delivery failures, and a dedicated admin Notification History view. Scheduled times are entered in the browser's local time and stored as UTC. Retry state is persisted in PostgreSQL so container restarts do not discard pending retries.


## Support Tickets (v0.10.0)

Customers can raise support tickets from the portal with a category, subject and description, follow a threaded conversation, subscribe per-ticket to push notifications, and see Open / Reviewed / In Progress / Resolved / Closed states. Resolved tickets reopen automatically when the customer replies; Closed is the terminal/archive state.

Admins have an active ticket queue plus a dedicated Closed view, filters for status/category/priority/customer search, threaded customer replies, internal notes, status and priority controls, unread markers and customer context. New tickets and customer replies use the Notification Platform; subscribed customers receive deep-linked push notifications for admin replies and status changes. Ticket creation/replies are rate-limited. Attachments and multi-agent assignment are intentionally deferred.


## Scheduled customer news banners (0.10.4)
Admins can queue non-overlapping customer portal announcements from the News page. Each banner has a severity and UTC-backed start/end window entered in the browser's local time. Active banners are displayed prominently throughout the customer PWA and update on a lightweight one-minute poll.



## v0.10.6a — Desktop portal alignment hotfix

- Centres the customer portal content rail within the workspace to the right of the desktop sidebar.
- Constrains active news/critical banners to the same rail and horizontal edges as normal portal content.
- Preserves the existing desktop content width and leaves the mobile layout unchanged.

## v0.10.6 — Ticket attachments

Support ticket conversations now accept authenticated attachments. Customer uploads are limited to five attachments per ticket and 15 MB per file; admin replies/internal notes do not consume the customer five-file quota but retain the 15 MB per-file safety limit. Allowed formats are JPG/JPEG, PNG, WebP, GIF, PDF, TXT and LOG. Images render as previews while every download remains authorization-gated through Share Manager.

Persistent files now use one storage root. Map a durable host path to `/share-manager`; Share Manager creates `/share-manager/backups` and `/share-manager/attachments` itself. Pending asynchronous uploads are cleaned after 24 hours. When upgrading from the old direct `/backups` mapping, point the same host backup directory at `/share-manager`; startup moves root-level `share-manager-*.dump` files into `backups/` automatically.

Example:
```yaml
volumes:
  - /mnt/unraid-smb/Nextcloud/sharemanager:/share-manager
```

If Nginx Proxy Manager sets a restrictive request-body limit, allow at least 20 MB for Share Manager. Attachments upload individually, so the proxy never needs to accept a combined 75 MB request.


## v0.10.6b — Admin desktop alignment hotfix

The admin desktop content rail is centred within the workspace remaining to the right of the fixed navigation sidebar. The existing 1400px maximum width is retained, so wide displays gain balanced whitespace without stretching admin cards and forms. Mobile/responsive layouts are unchanged.

### Portal analytics
v0.10.7 adds privacy-light portal adoption metrics: successful logins, 30-minute sessions, coarse page views and Requests-platform clicks. Metrics are aggregated per customer/day; Share Manager does not keep a detailed clickstream or third-party analytics profile.

### Referral credits (0.11.0 / 0.11.0a)

Share Manager can run a simple referral-credit programme without requiring public signup or payment automation. Every customer gets a random five-digit code. Admins may assign that code as another customer's referrer, after which future qualifying payments award the configured number of credits from that customer's billing tier.

Credits are ledger-backed and auditable. Payment voids reverse the original award, historical rewards do not change when tier settings change, and old payments are never rewarded retroactively when a referral relationship is added. Customers can see their code/balance in Portal → Referrals and redeem the configured number of credits for complimentary billing periods. Admins can review balances and redeem on a customer's behalf from the Referrals page.

### Jellyfin bulk provisioning (v0.14.0)

Integrations → Jellyfin → Manage Jellyfin user links → Create Jellyfin accounts for unlinked customers. Explicit confirmation required. Since v0.19.3, only eligible active/grace customers with mapped Jellyfin libraries are provisioned, using unique encrypted temporary passwords and verified package library permissions. Existing username conflicts require manual linking; existing mappings are preserved. See the v0.19.3 notes above for credential handoff.
