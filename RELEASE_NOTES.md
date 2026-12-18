## 0.20.3 — Strict Content Security Policy

- Enforce a restrictive same-origin CSP by default without `unsafe-inline` or `unsafe-eval`; retain baseline protections and a separate report-only fallback for isolated troubleshooting.
- Externalize scripts, handlers and styles across the admin interface, customer portal and PWA offline page. Retain existing CSRF checks, including dynamically refreshed stream-stop forms and attachment requests.
- Replace dynamic HTML interpolation in live activity, library selections and attachment lists with DOM construction and text values.
- Refresh and isolate service-worker caches; precache the offline stylesheet. Add static, HTTP and opt-in headless browser regression checks.
- No database changes. `SECURITY_CSP_ENFORCE=true` is the default; existing report-only configuration cannot silently downgrade it.

## 0.20.2 — Customer news alignment

Fix the desktop customer portal news banner alignment so its edges match the centered page content. Mobile layout, dismissal, and announcement visibility are unchanged. No configuration or database changes.

## 0.20.1 — Customer portal UI tidy-up

- Group customer password, two-factor authentication and notification controls under a collapsed-by-default Settings panel on Account, preserving the existing forms and actions.
- Give Watch History a bounded, keyboard-scrollable results area; keep filters, row counts and pagination outside the scroller.
- Add a shared top-right News icon with a dismissible current announcement and a link to all news. Dismissal persists per account in the browser; a new or edited announcement can be surfaced again. Critical announcements auto-expand globally; other severities auto-expand on Account and can be opened anywhere.
- Refresh portal and admin service-worker cache versions. No database migrations or new environment variables.

## 0.20.0 — Security hardening

- Add session-bound CSRF enforcement at the application route boundary, tokenized HTML forms and same-origin JavaScript mutations.
- Add optional administrator and customer TOTP with local QR setup, encrypted secrets, single-use hashed recovery codes, replay prevention, session revocation and administrator/operator recovery.
- Add bounded per-IP, per-account and per-pair login throttling; log rejected admitted attempts.
- Expose secure-cookie and trusted-proxy settings in Compose; disable public API docs by default; add security headers, report-only CSP and opt-in strict production credential checks.
- Add review-branch and pull-request regression testing plus dependency vulnerability scanning; require a clean runtime dependency scan before release publication. Upgrade python-multipart to 0.0.31 to address advisories detected in 0.0.20.
- Automatic additive schema migration. See SECURITY_UPGRADE.md for the release checklist and recovery/rollback limitations.

## 0.19.6 — Customer portal privacy policy

- Move the account-dashboard analytics disclosure to a dedicated public privacy page.
- Add a discreet footer link on customer pages and sign-in; keep the policy readable on mobile and without authentication.
- Document existing usage metrics, service integrations, security-related logging, support and notification processing.
- Preserve all existing collection and retention behaviour; exclude the policy page from portal analytics.
- Add regression coverage. No migration or new configuration required.

## 0.19.5 — Administrator audit log viewer and versioned browser title

- Add an authenticated, read-only audit viewer with a sidebar link and dashboard View all activity link.
- Add literal case-insensitive search, event/actor/customer/date filters, stable server-side pagination and responsive results.
- Export all matching rows as streamed CSV with spreadsheet formula protection; retain existing data and audit retention behaviour.
- Show the running application version in admin browser tab titles.
- Add regression coverage for filtering, pagination, export and access control. No database migration required.

## 0.19.4 — Bulk account credit grants

- Add fixed-amount and tier-specific one-calendar-month grants to the Customers bulk action bar.
- Show estimated recipient counts, totals and skips before confirmation; resolve costs server-side.
- Require a reason and valid positive whole-number fixed amount; exclude archived records and skip unavailable redemption tiers in month mode.
- Reuse individual account-credit ledger and audit entries without changing billing dates or financial reporting.
- Add regression coverage for mixed tiers, duplicate selections, archived accounts, invalid inputs and rollback. No migration required.

## 0.19.3 — Unified Plex and Jellyfin onboarding

- Opt-in Jellyfin account provisioning through existing customer reconciliation, including Plex onboarding and scheduled billing checks.
- Create only missing accounts for active/grace customers with mapped Jellyfin libraries; protect exempt, archived, suspended, cancelled and already-linked customers.
- Reject existing username collisions without silently claiming accounts.
- Share provisioning logic with manual bulk creation and replace the shared initial password with unique random temporary credentials.
- Encrypt credentials at rest with the existing persistent APP_SECRET; reveal only to authenticated administrators after verified library reconciliation, and erase on acknowledgement.
- Retain newly linked accounts when library verification fails and retry pending verification on subsequent billing cycles.
- Add integration controls, onboarding messaging and regression coverage; automatic provisioning is disabled by default.
- Additive startup database migration; no manual SQL or new environment variables.

## 0.19.2 — Customer bulk selection and Jellyfin access enforcement

- Add an always-visible Select all customers button for all non-archived customers, independent of search and filters; retain Select visible and Clear.
- Include the selected customer count in the bulk archive confirmation.
- Add opt-in automatic and on-demand removal of library access for unlinked Jellyfin users, using fresh server discovery and stored account IDs.
- Protect administrators and existing customer links; preserve accounts, passwords, watch history and all unrelated policy fields. Verify writes, audit removals and failures, and avoid redundant updates.
- Automatic enforcement runs on the billing cadence (15 minutes by default) and starts disabled on upgrade. Disabling it does not restore removed permissions.
- Add regression coverage for linked-account protection, live discovery, administrator protection, partial failures and missing policy information.
- Add one database setting via the existing automatic startup migration; no manual SQL or new environment variables.

## 0.19.1 — Admin billing notification customer identity

- Identify customers in admin renewal, grace, suspension, reactivation, payment and customer-linked NEXA expiry/overdue alerts.
- Prefer the portal username, falling back to Plex username or customer name; put the identifier first in admin titles.
- Preserve customer-facing content, schedules and deduplication; record delivered wording for retries and history.
- Add regression coverage. No database migration or configuration changes required.

## 0.19.0 — NEXA IPTV Phase 5: new-customer provisioning

- Add paid username/password and MAG/MAC IPTV account creation from existing Share Manager Package billing tiers.
- Apply a selected per-customer Template Studio snapshot on creation; defaults follow the Package when available.
- Stage new customers pending their **next newly applied payment**, or allow an immediately queued purchase with explicit approval (plus unpaid override when needed).
- Add a durable, immutable creation intent ledger; reuse the same account, package, duration, template and idempotency key across provider timeouts/retries.
- Use fresh NEXA lookup to detect already-existing usernames/MACs before first purchase; prevent duplicate orders, stale Package permissions and missing provider templates.
- Link created accounts with actual provider expiry and credit charge; encrypted generated password handoff and admin-only acknowledgement/erasure.
- Optional explicit approval to arm future Phase 3 payment-triggered renewals once account creation succeeds.
- Extend Phase 4 monitoring with provisioning-failure and undelivered-password alerts.
- Preserve all existing IPTV, Plex, Jellyfin and billing records; no automatic account creation during upgrade.
- Additive schema migration through existing startup; no manual SQL or extra environment variables.

## 0.18.0 — NEXA IPTV Phase 4: read-only health monitoring and alerting

- Added a dedicated NEXA monitoring dashboard showing account health, overdue billing, provider expiry, extension failures, credit balance and action queue.
- Added an automatically reconciled manual-intervention ledger with acknowledgement, resolution, re-opening and audit history.
- Added bounded provider GET-only monitoring for linked accounts and NEXA reseller package/credit balance, with rate-friendly polling and failure tracking.
- Added 30/90-day forecast for hypothetical next paid renewals (never an automatic spend signal).
- Added NEXA-specific admin notification events and event-key deduplication; configured notification channels and admin Web Push can subscribe.
- Added adjustable stale-account, expiry-warning, low-credit and polling thresholds.
- Phase 3 renewal engine, Packages, existing Plex/Jellyfin access and all provider-side NEXA account state are left unchanged.
- Database creates three additive monitoring tables on startup; no migration commands or new environment variables are required.

## 0.17.0 — NEXA Phase 3: safe payment-triggered paid renewals

- Opt-in six-month (monthly) and twelve-month (yearly) provider extensions from actual applied new payments only.
- Actual provider expiry lookup before first extension; never infer or replay historical payments.
- Transactional extension outbox, immutable purchase data, unique idempotency keys and database worker locks/retries.
- Prevent purchases on expired/voided payments, stale package mappings, disabled/blocked/trial accounts and manual-only billing changes.
- Record NEXA-confirmed expiry, charged/remaining credits and whether a response was a safe replay.
- Encrypt rotated IPTV passwords and provide admin-only reveal and acknowledgement; never include passwords in audit logs.
- Per-account enable/disable, immutable-job manual retry and extension history in the existing NEXA account interface.
- Reuse existing Packages, subscriptions, payments and NEXA links; add an extension-job ledger and additive account columns via startup schema migration.
- No account changes on installation, import or merely arming an account; first real purchase requires the next newly applied payment after opt-in.
- Add automated Phase 3 regression coverage.

## 0.16.0 — NEXA IPTV Phase 2: Package mapping and existing-account linking

- Opt-in 6-month and 12-month NEXA product mapping within the existing Share Manager Packages UI, with an optional default template.
- Manual linking of existing username and MAG IPTV accounts to Share Manager customers, with duplicate account-ID protection.
- NEXA account refresh uses the live provider's Unix-seconds expiry; never calculates or silently changes the provider expiry.
- Per-account desired template, manually recorded existing package, and explicit (non-API) template confirmation with audit entries.
- Unlink locally without deleting or changing the actual IPTV account.
- Fully read-only NEXA integration; all linked accounts have automation disabled; no changes to Plex, Jellyfin, billing or existing customers.
- New tables created via existing startup schema initialisation; no manual SQL migration or environment changes.
- Added NEXA Phase 2 regression tests and a pull-request test workflow.

## 0.15.0 — NEXA read-only integration (Phase 1)

- Added a fixed-origin HTTPS NEXA reseller API client (GET packages, GET templates, GET account lookup only).
- Added encrypted API-key storage in the existing Integrations record, derived from APP_SECRET.
- Added a collapsible NEXA section in the administrator Integrations UI, with save/test, catalog discovery and read-only lookup.
- Added safe API errors, timeout handling, no redirects, input validation and dedicated tests.
- New NEXA integration is deliberately disabled for Package entitlements; no account writes or extension jobs are possible.
- No schema migrations, new environment variables or changes to existing Plex/Jellyfin/billing data.

## v0.14.2c — Prefer named Plex player in stream limit messages

- Prioritize Tautulli's Player value (e.g. "Ste's Fire TV") over generic Device/Platform labels in stream-cap notifications, client termination messages, and audit history.
- Fall back to Device and Product when Player is missing.
- Preserve separate raw player/device/product values in Tautulli activity normalization.
- No schema, entitlement or enforcement-rule changes.

## v0.14.2b — Stream limit device context

- Include the violating player's device and already-active devices in stream-cap notifications.
- Show the same device context in stream-enforcement history and audit entries.
- Tell the blocked Plex client which device(s) already occupy their allowance, using Tautulli's device/player data.
- Preserve the two-sample enforcement guard, newest-stream policy, and billing/suspension behaviour.
- No database migration.

## v0.14.2a — Plex suspension UI polish

- Rework the soft-suspension policy editor into a dedicated stacked layout.
- Keep the placeholder-library selector and retention field aligned while moving the explanatory warning below them.
- Right-align the save action on desktop and make it full-width on smaller screens.
- UI-only hotfix; no logic, API or database changes.

## v0.14.2 — Plex soft suspension

- Per-Plex-integration placeholder library and calendar-month retention.
- Retain accepted shares through soft suspension; automatically remove after expiry.
- Preserve Tautulli active-stream suspension enforcement; do not reinvite previously removed users.
- Additive PostgreSQL columns for timestamps and per-server settings.

## v0.14.1a — Payment history notes

- Show the existing payment note next to the payment reference in the admin Payment history table.
- Update empty-table colspan. UI-only; no database or billing changes.

## v0.14.1 — Jellyfin package library entitlements

- Packages now show selectable Jellyfin libraries alongside Plex integration entitlements.
- Jellyfin library policies are applied to linked accounts based on active/grace package assignments; suspended or archived accounts receive no libraries. Exempt accounts and Jellyfin administrators remain unmanaged.
- Jellyfin policies are read, selectively patched for folder access, sent in full, and verified. Other user-policy fields are preserved.
- Applying package library changes synchronizes linked customers using that package. Linking accounts and ordinary customer reconciliation also sync Jellyfin.
- Library fetch failures do not erase saved entitlements. No database migration.

## v0.14.0 — Jellyfin user provisioning

- Bulk-create local Jellyfin users for non-archived customers who have no linked account, using initial password `Changeme!` (must be changed promptly).
- Preserve existing Jellyfin accounts: username collisions are skipped for manual linking, rather than claimed or overwritten.
- Automatically link each newly created Jellyfin user to the correct Share Manager customer by returned Jellyfin ID.
- Separate per-customer commits and audit entries; no automatic library/suspension enforcement.
- Version jumps from v0.13.4c to v0.14.0 reflecting Jellyfin integration milestone.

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

# 0.13.3a — Plex duplicate-share reconciliation hotfix

Avoid duplicate invites after reactivation: discover existing users using the full Plex user listing, refresh account state on Plex HTTP 400 already-sharing errors, update accepted shares rather than reinvite, and fail safely if Plex still cannot expose an existing share. Server-specific operations, no billing/schema changes.

# 0.13.3 — Suspended Playback Enforcement

- Tautulli worker stops already-running Plex sessions belonging to suspended, non-exempt customers, even when they have no active/grace subscription; this closes the gap after Plex library revocation.
- Suspension takes priority over concurrent-stream caps and uses a clear suspension message via Tautulli termination.
- Billing suspension transitions trigger a fresh, immediate Tautulli check; continuous polling also catches surviving/restarted sessions.
- Rechecks status and valid paid/manual access before stopping a session. Unmatched streams, exemptions and legitimately reactivated subscriptions are never terminated by this rule.
- Keeps the two-observation rule for ordinary stream-cap violations; suspension terminations use a two-minute retry cooldown.
- Records attempts in existing stream enforcement history with distinct audit actions and notifications. No schema migration.

# 0.13.2b — Seerr Invalid-Customer Permission Guard

- Adds an opt-in Seerr setting to revoke request-related permissions from Seerr users who do not map to a currently valid Share Manager customer with active/grace Plex access.
- Preserves all unrelated Seerr permission bits and protects Seerr Admin/Manage Users accounts from automatic revocation.
- Stores the original request-permission bits for unmanaged users and restores them automatically when the customer becomes valid again or enforcement is disabled.
- Suspended, cancelled, archived, unmatched, and non-Plex-entitled accounts are not considered valid request customers.
- Manual/background Seerr sync notices now report invalid-user blocks and permission restorations.

# 0.13.2a — Seerr Zero-Request Quotas

- Changed Package Seerr limit semantics to `-1 = unmanaged`, `0 = blocked`, and `1+ = rolling quota`.
- Added hard zero-request enforcement using Seerr's movie/TV request permission bits, including 4K request permissions, because Seerr natively treats a numeric quota limit of `0` as unlimited.
- Preserves each matched user's original request-permission bits before Share Manager modifies them, allowing package changes or removal of the managed policy to restore the prior request access.
- Existing Package limits using the old `0 = unlimited` meaning are migrated to `-1` exactly once during startup.
- Updated Package, admin integration, and customer portal quota displays to distinguish **Blocked**, **Unmanaged**, and positive rolling quotas.

# 0.13.2 — Package Management UI Refresh

- Reorganised each Package into full-width sections for billing tiers and integration entitlements, eliminating the cramped two-column editor.
- Replaced the always-visible Add Tier form with an expandable **Add billing tier** panel.
- Billing tiers now render as compact summary cards with price, cadence, grace period, stream limit, referral earning and redemption information at a glance.
- Tier editing uses a responsive field grid with clearer labels, helper text, save actions and archive/delete context.
- Integration entitlements now use collapsible cards; Plex library selection expands into a responsive grid while integrations without package-level settings stay compact.
- Package settings retain the v0.13.1 Seerr quota policy layout and move destructive package deletion into a visually separate danger row.
- No database migration and no changes to package, billing, Plex entitlement, referral-credit or Seerr quota behaviour.

# 0.13.1a — Seerr User Pagination Hotfix

- Fixes Seerr user discovery so Share Manager follows every `/user` page using `take`/`skip` instead of only inspecting Seerr's first page.
- Matching diagnostics and manual sync now reflect the complete Seerr user population.
- Keeps the 0.13.1 identity order: cached ID → `plexUsername` → `username` → email.
- No database migration.

# 0.13.1 — Seerr Matching & Package UI

- Fixed Seerr customer matching for Plex-linked accounts whose visible identity is exposed in Seerr's `username` field rather than `plexUsername`.
- Matching order is now cached Seerr ID, exact `plexUsername`, exact `username`, then exact email. All text identity matches are trimmed and case-insensitive, and ambiguous matches are rejected rather than guessed.
- Unmatched customers now receive a more useful diagnostic describing the identity fields checked and the number of Seerr users inspected during bulk sync.
- Reworked the Package editor's Seerr quota policy into a responsive full-width collapsible section with separate Movies and TV groups, clearer helper text, and a dedicated save row.
- No database migration is required.

# 0.13.0 — Seerr Management Integration

- Upgraded the existing external Requests Platform link into an optional managed Seerr integration using Seerr API-key authentication.
- Customers are matched to Seerr from their existing Plex identity; exact Plex username is primary and email is a safe fallback. The resolved Seerr user ID is cached.
- Packages can now define movie and TV-season request quotas plus a policy priority. TV usage is explicitly measured in seasons.
- Multi-package customers use the highest-priority assigned Package policy. Active, grace and suspended assignments qualify; cancelled history does not.
- Optional quota management reconciles Seerr user overrides automatically every 15 minutes and via manual Sync/Reconcile actions.
- Admin Integrations now shows matched/unmatched users, policy drift, current quota usage, lifetime movie requests, lifetime TV seasons and total Seerr request records.
- The customer Account portal shows live movie/TV-season quota meters and a link to open Seerr.
- Seerr failures are non-fatal to portal/account management; cached match/error state remains visible to administrators.

# 0.12.0d — FAQ category picker fix

- Replaced the browser-dependent FAQ category `datalist` with a real visible category selector plus editable text field.
- Existing FAQ categories are populated into the selector on both Create FAQ and Edit FAQ.
- Selecting an existing category copies it into the editable Category field.
- Selecting **New category…** clears/focuses the field for a new category name.
- Typing an exact existing category name keeps the selector synchronized.
- No database changes.

# 0.12.0c — FAQ category suggestions

- FAQ Category fields now act as editable comboboxes using existing FAQ categories as suggestions.
- Admins can select a previously used category or type a brand-new category directly in both Create FAQ and Edit FAQ forms.
- Suggestions are derived from categories currently in use, so categories disappear naturally once no FAQ entries use them.
- No database changes.

# 0.12.0b — Mobile Payment History nav polish

- Keeps the longer **Payment History** label on one line in the customer mobile bottom navigation.
- Uses responsive label sizing only for that navigation item, preserving the existing icon, wording and spacing for the other controls.
- No functional or database changes.

# 0.12.0a — Portal service-aware UI cleanup

- Plex-specific customer portal UI now appears only when at least one currently assigned Package maps a Plex library entitlement.
- Non-Plex customers no longer see Activity navigation, Plex account fields, or concurrent-stream information.
- Mixed-service customers retain Plex UI whenever any assigned Package has a Plex library mapping.
- Suspended Plex subscriptions retain Plex UI; cancelled/historical Plex subscriptions do not.
- Direct access to the Plex Activity page/API/stream-stop endpoint is also guarded for non-Plex customers.
- Renamed customer-facing **History** to **Payment History** to distinguish billing history from Plex watch history.
- No database migration required.

# 0.12.0 — Customer FAQ / Knowledge Base

- Added an admin FAQ / Knowledge Base area with create, edit and delete workflows.
- FAQ entries have a question, answer, category, manual sort order, Draft/Published state and Global visibility flag.
- Non-global FAQs support many-to-many Package targeting; one entry can apply to any number of Packages.
- Customer visibility is filtered server-side using currently assigned subscription Packages (`active`, `grace`, `suspended`). Cancelled/historical assignments do not qualify.
- Global published FAQs remain visible to all portal customers.
- Customer portal gains FAQ links in the desktop sidebar and mobile hamburger; the four-button bottom navigation is unchanged.
- FAQ answers support a deliberately restricted safe format: paragraphs, `**bold**`, bullet lists and HTTP(S) Markdown links. Raw HTML is escaped.
- Customer FAQ page uses accessible accordion entries grouped by category and instant client-side search over only the already-authorized FAQ set.
- FAQ create/update/delete operations are recorded in the existing audit log.
- Portal analytics gains a coarse `faq_views` page counter; FAQ searches and individual accordion opens are not tracked.

# 0.11.1a — Referrals favicon hotfix

- Restored the standard Share Manager favicon and Apple touch icon metadata on the customer Referrals page.
- No functional or database changes.

# 0.11.1 — Unified Account Credits

- Retired new complimentary-access grants from the admin UI; historical SubscriptionCredit records remain read-only for audit/history.
- Added admin **Grant credits** on customer cards, with required positive amount and reason.
- Admin grants append `admin_grant` entries to the existing credit ledger and affect spendable balance without inflating referral-earned statistics.
- Account-credit redemption now remains available even when automatic referral earning is disabled.
- Existing tier-specific `credits -> +1 calendar month` redemption is the sole modern mechanism for converting non-cash value into access.
- Customer/admin history labels old complimentary records as **Legacy complimentary access**.

## 0.11.0a — Tier-specific one-month referral redemption

- Added a per-Billing-Tier **Redeem 1 month** credit cost alongside referral credits earned per payment.
- Referral redemption now always extends the customer’s paid-through date by exactly one calendar month, regardless of whether the tier itself is monthly, yearly, or weekly.
- Active/grace subscriptions extend from the existing paid-through date; fully lapsed subscriptions restart the redeemed month from the redemption time.
- Customer portal previews the exact before/after access dates before confirmation.
- Admin redemption uses the same tier-aware engine and ledger.
- A redemption cost of `0` disables referral redemption for that tier.
- Historical ledger entries snapshot the credits spent and resulting coverage dates.
- Existing global referral reward-period settings are retained in the schema for upgrade compatibility but are no longer used for redemption.

## 0.11.0 — Referral Credits

- Every customer now receives an immutable random five-digit referral code.
- Admins can link a customer to one referrer from the customer editor or during onboarding; referral relationships are prospective and never back-award historic payments.
- Billing tiers now define a `Referral reward` credit value per qualifying payment (`0` disables earning for that tier).
- Qualifying payments create an idempotent referral-credit ledger entry; voiding a payment creates the exact inverse entry rather than rewriting history.
- Tier reward values are snapshotted at payment time, so later tier edits do not alter historical credit earnings.
- New admin Referrals view shows relationships, balances, lifetime earnings and the recent credit ledger, plus configurable redemption policy.
- Customer portal gains a Referrals page with referral code copy action, balance, lifetime earnings, referral count, privacy-safe credit history and self-service redemption.
- Credits redeem through the existing complimentary-access engine; the default policy is 10 credits for 1 complimentary billing period and is admin-configurable.

# 0.10.6b — Admin Desktop Alignment Hotfix

- Centres the admin desktop content rail within the workspace to the right of the fixed sidebar.
- Preserves the existing 1400px admin maximum width and page-specific layouts.
- Leaves the responsive/mobile admin layout unchanged.
- No functional, database, ticket-attachment, backup, or storage changes.

# 0.10.6a — Desktop Portal Alignment Hotfix

- Centre the customer portal content rail within the post-sidebar desktop workspace.
- Align customer-facing news banners to the exact same desktop content rail.
- Preserve the established portal content width and mobile layout.
- No database, API, storage, ticket-attachment, or functional changes.

# 0.10.6 — Ticket Attachments

- Added customer/admin ticket attachments with asynchronous one-file-at-a-time uploads.
- Customer quota: 5 attachments per ticket total; admin uploads do not consume that quota.
- 15 MB maximum per file for all uploaders.
- Allowlist/content validation for JPG/JPEG, PNG, WebP, GIF, PDF, TXT and LOG.
- Added authenticated attachment download routes; customer authorization also blocks private internal-note attachments.
- Added image thumbnails/previews in ticket threads and live-polled messages.
- Pending uploads expire after 24 hours; files use UUID storage names and SHA-256 metadata.
- Consolidated persistent storage beneath `/share-manager`, with `backups/` and `attachments/` children.
- Added upgrade migration for root-level legacy Share Manager `.dump` files after remapping the old backup host path to `/share-manager`.
- Added attachment storage health/usage to Disaster Recovery.

# 0.10.5 — Portal Navigation & News

- Adds a mobile customer hamburger menu while retaining Account, Activity, Support and History in the bottom navigation.
- Menu includes the four core destinations plus News, configured Requests Platform and Sign out.
- Adds a customer News page with current and upcoming scheduled announcements.
- Upcoming banner times render in the customer's browser-local timezone.
- Moves the mobile Requests Platform entry out of the Account page and into the portal menu.
- Adds a customer Support unread badge backed by a lightweight 10-second visible-tab poll.
- Support badges update in the bottom bar, mobile menu and desktop portal sidebar; viewing the ticket clears its unread state.
- No database schema changes.

## 0.10.4b

- Removed scheduled banner expiry/end-time text from the customer portal. Admin scheduling and timing remain unchanged.

# 0.10.4a

- Customer news visibility now follows severity: Info, Advisory, and Warning banners display on Account only; Critical banners remain global across the customer portal.
- The live banner refresh endpoint respects the same Account/global scope so scheduled transitions remain correct without a page refresh.
- Scheduling and overlap validation are unchanged.

# 0.10.4 — Scheduled customer news banners

- Adds an admin News page for scheduled portal announcements.
- Banners have title, body, severity, local start/end date-times, and conflict validation.
- Multiple future banners can be queued, but overlapping active windows are rejected.
- Active banners are shown prominently across the customer portal with subtle Info/Advisory/Warning/Critical styling.
- Customer PWAs poll once per minute while visible so scheduled banners can appear/end without a full navigation refresh.
- Admins can end an active banner or cancel a queued banner while preserving audit/history.

## v0.10.3 — Mobile UI consistency pass

- Added a mobile-only set of shared control/layout tokens for consistent sizing and spacing.
- Standardised primary/secondary action height, padding, radius and typography while preserving compact utility controls.
- Standardised input/select/textarea sizing and 16px mobile form text to avoid inconsistent controls and browser zoom behaviour.
- Harmonised mobile card padding/radius, headings, status badges, empty states, action gaps and collapsible section headers.
- Normalised customer and admin bottom-navigation touch areas and label alignment.
- Desktop presentation and application behaviour are unchanged.
- Bumped admin and customer PWA cache versions to 0.10.3.

## v0.10.2 — Requests Platform integration

- Added database-backed Requests Platform settings with enable/disable, friendly name, external URL and button label.
- Added admin configuration under Integrations.
- Added a desktop customer-portal Request sidebar link.
- Added a mobile Account-page Request Content card while preserving the existing four-item bottom navigation.
- Validates configured URLs as HTTP/HTTPS and hides customer links when disabled or unconfigured.
- Bumped admin and customer PWA cache versions to 0.10.2.

# 0.10.1 — Live Ticket Updates

- Added 5-second pseudo-realtime polling to open admin and customer ticket conversations.
- Poll endpoints return only messages newer than the last message already rendered.
- Added live ticket status/priority metadata refresh without replacing the reply composer or wiping drafted text.
- Added a 10-second admin ticket-summary poll so the sidebar active-ticket count stays current across admin pages.
- Added unread emphasis to the live admin ticket badge.
- Polling pauses for hidden tabs/PWAs and resumes immediately on visibility return.
- Customer polling remains portal-session/customer scoped and excludes private internal notes.
- No database schema changes are required.
- Bumped admin and customer PWA caches to 0.10.1.

# 0.10.0b

- Fixed excess blank scroll space below the admin ticket composer on mobile.
- Scoped off-canvas/sticky navigation CSS to `#site-sidebar` so the ticket Workflow/Customer `<aside>` no longer inherits navigation-sidebar viewport sizing.
- Preserved the 0.10.0a ticket-count badge and mobile drawer shadow behavior.
- Bumped admin and customer PWA cache versions to 0.10.0b.

# v0.10.0 — Support Tickets

- Added customer support-ticket creation with category, subject and description.
- Added human-friendly ticket references (`TKT-000001`).
- Added threaded customer/admin replies, per-ticket push subscriptions and deep links.
- Added Open, Reviewed, In Progress, Resolved and Closed workflow states.
- Customer replies automatically reopen Resolved tickets.
- Added admin active queue and separate Closed archive view with status/category/priority/search filters.
- Added Low/Normal/High/Critical priorities, unread markers and last-activity sorting.
- Added private internal admin notes and audit-log entries for ticket actions.
- Added notification events for new tickets/customer replies and direct customer pushes for admin replies/status changes.
- Added customer-level default for subscribing newly-created tickets.
- Added database-backed rate limits for customer ticket creation and replies.
- Added Support navigation to admin and customer PWAs.
- Bumped admin/customer PWA caches to 0.10.0.

# v0.9.3 — Notification Operations Hardening

- Added scheduled critical customer broadcasts. Admins choose a browser-local date/time; the UI converts it to UTC for storage and delivery.
- Scheduled broadcasts resolve their eligible customer/device audience at send time and can be cancelled before they are due.
- Scheduled broadcasts use stable event keys so a worker/container interruption can safely resume without re-sending to devices that already accepted the same broadcast.
- Added automatic retry/backoff for transient notification failures: 1 minute, 5 minutes and 15 minutes after the initial attempt.
- HTTP 429, HTTP 5xx, transport/network errors and temporary Web Push errors are retried. Permanent endpoint failures and expired Web Push subscriptions are terminal; 404/410 push subscriptions remain automatically disabled.
- Test notifications are never retried automatically.
- Added a dedicated Notification History admin page with filters for event, channel and result, pagination, attempt counts, next-retry visibility, response details, and scheduled-broadcast history.
- Added a 30-second notification worker for due scheduled broadcasts and retry processing.
- Existing notification records remain valid; additive PostgreSQL columns provide retry state and a new scheduled broadcast table stores future announcements.
- Bumped admin and customer PWA cache versions to 0.9.3.

# v0.9.2 — Admin Push Preferences & Mobile Tautulli Polish

- Added admin Web Push event preferences with a master enable/disable switch.
- Existing installs default to all admin push event categories enabled, preserving 0.9.x behavior until the admin saves narrower preferences.
- Admin push test remains available regardless of the master preference switch.
- Mobile Integrations UI now collapses the Tautulli section beneath its heading; desktop remains expanded.
- PWA cache versions bumped to 0.9.2.

# v0.9.1a — Mobile Watch-History Spacing

- Added a small bottom gap beneath the collapsed mobile Watch History Filters control so its spacing matches the history-card list.
- Expanded filter-panel spacing and desktop layouts are unchanged.
- Bumped PWA cache versions so installed clients pick up the CSS hotfix.

# v0.9.1 — Critical Customer Broadcasts

- Added an admin-only Critical customer broadcast composer under Integrations → Notifications.
- Broadcasts fan out through Web Push to every eligible customer device with the master push-notification setting enabled.
- Critical broadcasts intentionally bypass category-level customer notification choices so maintenance/service-disruption notices cannot be accidentally hidden while push remains enabled.
- Archived, Cancelled, portal-disabled customers and disabled/stale subscriptions are excluded.
- The composer shows the current eligible customer/device audience before sending, requires confirmation, and supports deep-linking to Account, Activity or History.
- Each broadcast is recorded as a canonical `system.critical_broadcast` NotificationEvent; per-device attempts continue to use NotificationDelivery and expired subscriptions retain the existing 404/410 cleanup behavior.
- Sending a broadcast writes an admin audit entry with customer/device/delivery counts.
- Critical Web Push notifications request persistent interaction where supported by the browser.
- Customer notification settings now explain that service-status/maintenance broadcasts remain enabled whenever the master push setting is enabled.

# v0.8.5e

Watch-history backfill progress hotfix.

- Stops treating partially discovered per-library totals as the final history denominator.
- During total discovery the Tautulli integration now shows cached rows plus measured library-history targets instead of misleading `X / X` progress.
- The overall processed/total row count and percentage bar appear only after every active customer/library checkpoint has a known total.
- The status badge distinguishes the discovery phase (`scanning`) from normal measured backfill (`syncing`).
- No history reset or re-sync is required; existing backfill checkpoints continue normally after upgrade.

# v0.5.3

This release continues the v0.5.2 correctness work and hardens disaster recovery, payment rollback, pending Plex invitations, authentication sessions, CI, and worker failure visibility.

## Backups / restore

- Backup storage failures such as an NFS/CIFS `ESTALE` (stale file handle) are now surfaced as an actionable Backups-page error instead of a raw 500.
- The scheduled backup worker now catches storage/settings-read failures inside its retry boundary and logs worker exceptions.
- PostgreSQL restore now uses `pg_restore --single-transaction` together with the existing validation and `--exit-on-error` flags, so restore changes are atomic where PostgreSQL supports them.
- Restore enters application maintenance mode: new non-health requests return 503, new billing/backup/Tautulli cycles do not start, and restore waits for any already-running serialized background DB cycle to finish.
- After restore, Share Manager verifies that core application tables exist before reporting success.
- SQLite backup creation now uses SQLite's online backup API instead of a raw file copy. SQLite restore validation now runs `PRAGMA integrity_check` and verifies core Share Manager tables.

A stale `/backups` mount still requires the host/container mount to be repaired. Application code can report this cleanly but cannot remount host NFS/CIFS storage from inside the container.

## Billing / payment maintenance

- New applied payments capture the exact subscription/customer state they replaced.
- Voiding the latest payment restores that captured state, including manually initialized coverage that was not represented by an earlier ledger event.
- For pre-v0.5.3 legacy payments with no recoverable prior state, Share Manager now refuses the destructive void and presents a repair message instead of clearing dates and granting indefinite active access.

## Plex pending invitations

- Pending invitations are now treated as entitlement state.
- Suspending a not-yet-accepted customer removes that server's pending invitation/share.
- Changing package before acceptance replaces the pending server invitation with one carrying the current desired libraries.
- Server-specific deletion is preferred; if Plex does not expose a server share id, Share Manager only falls back to cancelling the whole invite when it is safe to do so without affecting another server.

## Authentication

- Sessions are now server-expiring signed tokens with a seven-day default maximum age.
- Session validity includes a derived version of the configured admin credentials, so changing the admin password invalidates existing sessions.
- `SESSION_COOKIE_SECURE=true` can be used for HTTPS-only deployments. It remains false by default for local HTTP compatibility.

## Release pipeline

- GitHub release publishing now runs the Python test suite before creating/pushing a version tag or publishing the container.

## Validation

The repository contains 58 tests after this release (53 from v0.5.2 plus five additional regression tests). In the build sandbox, the full suite passed with a lightweight local PlexAPI import stub because external package installation was unavailable; service logic and all new regression tests passed. GitHub CI now installs the real pinned dependencies and runs the full suite before publishing.


## v0.5.4

- Removed the runtime SQLite fallback. `DATABASE_URL` is now mandatory and must resolve to PostgreSQL.
- Removed SQLite creation, validation, restore and upload handling from Disaster Recovery. Only PostgreSQL `.dump` files are accepted.
- Removed SQLite-specific SQLAlchemy runtime connection arguments.
- Kept SQLite only in isolated unit-test fixtures; it is not a deployable Share Manager backend.
- Fixed a v0.5.3 regression where downloading a stored backup incorrectly entered restore maintenance mode and acquired the database worker lock.

## v0.5.5
- Desktop navigation sidebar now stays anchored to the viewport while main page content scrolls. Mobile off-canvas navigation is unchanged.


## v0.5.6 — Customer archiving
- Added reversible customer archiving so stale customers can be removed from the operational Customers view without deleting payments, subscriptions, credits, audit history, or Tautulli activity.
- Customers must be Cancelled before they can be archived, preventing active Plex access from being hidden accidentally.
- Added an Archived customers view with History, Edit, and Restore controls.
- Archived customers are excluded from dashboard operational counts, revenue forecasts, billing processing, payment-entry customer selection, Tautulli matching, and Tautulli dashboard aggregates.

## v0.5.7
- Added customer multi-select and a sticky bulk-action bar.
- Added Select visible and Clear selection controls that work with current filters.
- Added bulk status updates, package/tier changes, Plex reconciliation, and safe archival.
- Bulk package changes require an explicit start date and use the same new-period semantics as the existing Change package action.
- Bulk archive preserves history and skips any customer that is not Cancelled and non-exempt.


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

## 0.7.0
- Added installable PWA manifest and standalone display metadata.
- Added standard, maskable, Apple touch and favicon icon assets.
- Added root-scoped service worker with versioned static-only caching.
- Added a deliberate offline/unreachable page instead of caching live admin data.
- Added standalone safe-area handling for mobile status/gesture areas.


## v0.7.1 — Mobile quick navigation
- Added a persistent mobile bottom navigation bar for Dashboard, Customers, and Payments.
- Added current-page highlighting to both the bottom navigation and sidebar drawer.
- Added safe-area-aware bottom spacing so navigation does not cover page controls on installed PWAs or gesture-navigation devices.
- Kept all secondary areas in the existing hamburger drawer.
- Bumped the PWA service-worker cache version so updated navigation/CSS replaces the 0.7.0 shell cleanly.

## v0.7.2 — Phone-first Dashboard
- Tightened the mobile Dashboard header and primary billing/customer stat cards.
- Reworked forecast totals into a compact two-up mobile layout with annualised revenue spanning the row.
- Moved mobile package distribution behind an expandable section to reduce default scroll length.
- Prioritised live Plex activity with a dedicated compact Watching now/7-day/30-day strip.
- Moved secondary Tautulli usage metrics behind an expandable mobile section.
- Converted Recent Activity into an expandable mobile card feed while preserving the desktop table.
- Preserved desktop Dashboard behaviour and live Tautulli heartbeat semantics.

## 0.7.3
Customers mobile UX polish: compact filter sheet, improved selection/bulk controls, denser customer cards and stronger live-stream visibility. Desktop behavior remains unchanged.


## v0.7.5
- Stream Limits mobile-first UI: compact stats, quick date filters, collapsible filter panel, mobile enforcement cards, clearer success/failure presentation, tappable customers, and no horizontal scrolling.


## v0.7.5a
- Fixed Stream Limits filtering when `All customers` submits an empty `customer_id`; blank values now mean no customer filter instead of triggering FastAPI integer validation.
- Invalid non-numeric customer filter values now redirect safely back to the unfiltered Stream Limits page.


## v0.7.6
- Phone-first Backups and Integrations pass: compact DR status/settings, mobile backup cards, touch-friendly restore controls, denser Plex/Tautulli/notification integration cards, and mobile notification-delivery cards without horizontal scrolling. Desktop behavior remains unchanged.

## v0.8.0
Customer portal foundation: opt-in per-customer credentials, one-time temporary-password display, bcrypt hashing, separate timed portal sessions, login throttling, cancellation/session revocation, and a read-only subscription/account dashboard.


### 0.8.0 build compatibility fix
Pinned `bcrypt==4.0.1` alongside Passlib 1.7.4. Newer bcrypt releases are incompatible with Passlib 1.7.4's backend self-test on Python 3.12 and can fail before hashing otherwise-valid portal passwords.


## v0.8.1 — Customer activity
- Added a read-only customer Activity portal page backed by the existing cached Tautulli analytics.
- Customers can see last streamed/title, 30-day and lifetime watch time/play counts, current stream allowance, live sessions, and their own recent stream-limit enforcement history.
- Live sessions refresh asynchronously using the configured Tautulli live interval.
- Customers can stop only their own currently active Plex sessions. Ownership is re-verified server-side against a fresh Tautulli activity response before termination; arbitrary session keys cannot be used to stop another customer's playback.
- Customer-initiated stops are recorded in the admin audit log but are not counted as stream-limit enforcement events.

## 0.8.2
- Added customer-facing History tab to the portal.
- Added read-only payment history with amount, date, source, billing periods, and coverage.
- Reversed payments remain visible and are excluded from lifetime-paid totals.
- Added complimentary-access history with coverage and customer-facing reason.
- Added subscription/package history including tier, price, interval, status, and recorded coverage.
- Internal audit entries, admin/payment notes, external references, reconciliation details, and system logs remain admin-only.
- Expanded portal bottom navigation to Account / Activity / History.

## 0.8.3 — Customer portal UX/PWA polish
- Added a desktop customer-portal sidebar with Account, Activity, History and sign-out; mobile keeps the compact bottom navigation.
- Added active navigation states and shared portal iconography across desktop/mobile.
- Added a dedicated customer-portal PWA manifest and `/portal/`-scoped service worker so customer installs launch directly into the portal rather than the admin interface.
- Added customer self-service password changes. Password changes rotate the portal session version, revoke other customer sessions, and refresh the current session safely.
- Tightened desktop content width, mobile safe-area spacing, touch targets and portal security-form layout.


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
Watch-history usability hotfix: server-side 10/25/50 row pagination and stable metadata alignment, including browser platform normalization to Web.


### v0.8.5c library history hotfix
Detailed Tautulli watch history now resolves library names by syncing history per Plex library section. Existing cached history with missing library names is repaired asynchronously by the resumable full-history worker.

## v0.8.5d

### Force full watch-history re-sync hotfix
- Adds an admin-only **Force full re-sync** action under Integrations → Tautulli.
- The action deletes only Share Manager's cached Tautulli watch-history rows and per-library backfill checkpoints.
- Customer, package, billing, payment, subscription, Plex entitlement, stream-limit and audit history data are left untouched.
- Legacy per-customer history checkpoint fields are reset for upgrade consistency.
- The operation is serialized against background DB workers to prevent a backfill page racing with the cache reset.
- The existing asynchronous backfill worker automatically reseeds library checkpoints on its next cycle and rebuilds the full history from Tautulli.
- Adds a destructive-action confirmation and records the operation in the audit log.

## 0.9.0a — Mobile watch-history filter UX hotfix

- Replaces the cramped mobile Watch History filter grid with a collapsible Filters panel.
- Stacks Search, Device, Library, Type, From, To, Reset and Apply vertically at full width on narrow screens.
- Automatically leaves the panel expanded after a filtered page load so active criteria stay visible.
- Desktop Watch History filtering is unchanged.
- Bumps both PWA cache names so installed admin/customer PWAs pick up the updated stylesheet.

## 0.9.0 — Notification Platform

- Added canonical notification event records as the common source for all notification delivery channels.
- Added native Web Push for the admin PWA and customer portal PWA using VAPID.
- Added automatic persistent VAPID key generation.
- Added per-device push subscription storage, failure tracking and stale-subscription disabling.
- Added customer notification preferences for payment, billing status, renewal, Plex invite and stream-limit events.
- Added customer and admin push test actions plus current-device enable/disable controls.
- Added push notification deep links through the service workers.
- Extended the notification delivery ledger with channel/recipient metadata.
- Preserved Home Assistant, Discord and generic webhook behavior.
- During Tautulli history discovery, the progress bar now uses measured library histories as the best available progress analogue until the final row denominator is known.

## 0.10.7 — Portal Analytics
- Adds privacy-light, first-party customer portal analytics aggregated per customer/day.
- Tracks successful logins, sessions, coarse portal page views, and Requests-platform clicks.
- Admin Dashboard shows 7/30/90-day adoption summaries.
- Customer History shows restrained 30-day portal usage and last-active information.
- Customer Account includes a transparency note explaining what is and is not collected.
- Explicitly does not retain clickstream navigation, IP histories, mouse/scroll telemetry, or advertising analytics.
