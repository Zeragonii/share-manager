"""Jellyfin library entitlement reconciliation, keyed by stored linked account IDs."""
import base64
import hashlib
import secrets
from datetime import datetime
from cryptography.fernet import Fernet, InvalidToken
from functools import wraps
from threading import RLock
from sqlalchemy.orm import joinedload
from ..models import (ACCESS_SUBSCRIPTION_STATES, AuditLog, BillingTier, Customer,
                      Integration, JellyfinAccount, Package, PackageEntitlement, Subscription)
from ..integrations.jellyfin import JellyfinIntegration, JellyfinError
from ..config import settings


# Serialize link/create operations and entitlement writes within the single-worker app.
# A newly linked account must not be stripped by an older discovery snapshot.
_jellyfin_lock = RLock()


def serialized_jellyfin(func):
    @wraps(func)
    def wrapped(*args, **kwargs):
        with _jellyfin_lock:
            return func(*args, **kwargs)
    return wrapped


@serialized_jellyfin
def reconcile_unlinked(db, integration: Integration):
    """Remove library access from live non-admin accounts without a stored link.

    Never match by name, write linked accounts, delete users, or disable logins.
    Discovery must succeed before any policy write. Each update is verified by
    the existing Jellyfin client; independent failures do not stop the sweep.
    """
    db.refresh(integration)
    if integration.kind != "jellyfin" or not integration.enabled:
        raise JellyfinError("Configure and enable Jellyfin first")
    client = JellyfinIntegration(integration.base_url, integration.secret)
    users = client.users()
    linked_ids = {row.jellyfin_user_id for row in db.query(JellyfinAccount).filter(
        JellyfinAccount.integration_id == integration.id,
        JellyfinAccount.customer_id.is_not(None),
    ).all()}
    result = {"applied": 0, "unchanged": 0, "linked": 0, "skipped_admin": 0, "failed": 0}
    for user in users:
        if user["admin"]:
            result["skipped_admin"] += 1
            continue
        if user["id"] in linked_ids:
            result["linked"] += 1
            continue
        try:
            state = client.apply_libraries(user["id"], [])["state"]
        except JellyfinError:
            result["failed"] += 1
            db.add(AuditLog(action="jellyfin.unlinked.error", target_type="integration",
                            target_id=str(integration.id),
                            detail=f"Could not verify removal for {user['name']} (ID {user['id']})"))
            db.commit()
            continue
        result[state] += 1
        if state == "applied":
            db.add(AuditLog(action="jellyfin.unlinked.revoke", target_type="integration",
                            target_id=str(integration.id),
                            detail=f"Removed all library access for {user['name']} (ID {user['id']})"))
            db.commit()
    return result



def _credential_cipher():
    if not settings.app_secret or settings.app_secret == "dev-only-change-me":
        raise JellyfinError("Configure a strong, persistent APP_SECRET before provisioning Jellyfin accounts")
    key = base64.urlsafe_b64encode(hashlib.sha256(
        ("share-manager/jellyfin/v1:" + settings.app_secret).encode()).digest())
    return Fernet(key)


def reveal_initial_password(account):
    if not account.initial_password_encrypted:
        raise JellyfinError("No temporary password is retained")
    try:
        return _credential_cipher().decrypt(account.initial_password_encrypted.encode()).decode()
    except (InvalidToken, ValueError):
        raise JellyfinError("Unable to decrypt Jellyfin password; verify APP_SECRET") from None


def desired_libraries(db, customer, integration):
    desired = set()
    if not customer.archived and not customer.exempt and customer.status in ACCESS_SUBSCRIPTION_STATES:
        subscriptions = db.query(Subscription).options(
            joinedload(Subscription.billing_tier).joinedload(BillingTier.package).joinedload(Package.entitlements)
        ).filter(Subscription.customer_id == customer.id).all()
        for sub in subscriptions:
            if sub.status in ACCESS_SUBSCRIPTION_STATES:
                for entitlement in sub.billing_tier.package.entitlements:
                    if entitlement.integration_id == integration.id and entitlement.resource_type == "library":
                        desired.add(entitlement.resource_id)
    return sorted(desired)


@serialized_jellyfin
def provision_customer(db, customer, integration, *, remote_users=None):
    """Create only eligible accounts; never claim an existing username."""
    db.refresh(customer)
    if not integration.enabled or integration.kind != "jellyfin":
        return "ineligible"
    if db.query(JellyfinAccount).filter_by(customer_id=customer.id).first():
        return "linked"
    desired = desired_libraries(db, customer, integration)
    if not desired:
        return "ineligible"
    username = (customer.plex_username or customer.portal_username or customer.name or "").strip()
    if not username or len(username) > 120 or any(c in username for c in "\r\n\t"):
        raise JellyfinError("Customer has no usable Jellyfin username")
    cipher = _credential_cipher()
    client = JellyfinIntegration(integration.base_url, integration.secret)
    users = client.users() if remote_users is None else remote_users
    if any(user["name"].strip().casefold() == username.casefold() for user in users):
        return "conflict"
    password = secrets.token_urlsafe(24)
    encrypted = cipher.encrypt(password.encode()).decode()
    created = client.create_user(username, password)
    if any(user["id"] == created["id"] for user in users) or db.query(JellyfinAccount).filter_by(
            integration_id=integration.id, jellyfin_user_id=created["id"]).first():
        raise JellyfinError("Jellyfin returned an existing account ID; manual review required")
    account = JellyfinAccount(integration_id=integration.id, jellyfin_user_id=created["id"],
        username=created["name"], customer_id=customer.id, is_administrator=False,
        is_disabled=False, last_seen_at=datetime.utcnow(), initial_password_encrypted=encrypted,
        provisioning_pending=True)
    db.add(account)
    db.add(AuditLog(action="jellyfin.user.create", target_type="customer",
                    target_id=str(customer.id), detail=f"Created and linked Jellyfin user {created['name']}"))
    db.commit()
    # The password stays encrypted and cannot be revealed until the policy is verified.
    reconcile_customer(db, customer, allow_provision=False)
    db.refresh(account)
    if account.provisioning_pending:
        raise JellyfinError("Jellyfin account created, but library verification is still pending")
    return "created"


@serialized_jellyfin
def reconcile_customer(db, customer: Customer, *, allow_provision=True):
    account = db.query(JellyfinAccount).filter(JellyfinAccount.customer_id == customer.id).first()
    if not account:
        if not allow_provision:
            return []
        integration = db.query(Integration).filter_by(kind="jellyfin", enabled=True, jellyfin_auto_provision=True).order_by(Integration.id).first()
        if not integration:
            return []
        state = provision_customer(db, customer, integration)
        if state == "conflict":
            raise JellyfinError("Jellyfin username already exists; link the existing account manually")
        return ["Jellyfin account created and library access verified; temporary password available in Integrations"] if state == "created" else []
    integration = db.get(Integration, account.integration_id)
    if not integration or integration.kind != "jellyfin" or not integration.enabled:
        return []
    if account.is_administrator:
        return ["Jellyfin administrator left unmanaged"]
    if customer.exempt:
        return ["Jellyfin exempt customer left unmanaged"]
    desired = desired_libraries(db, customer, integration)
    result = JellyfinIntegration(integration.base_url, integration.secret).apply_libraries(
        account.jellyfin_user_id, sorted(desired))
    if result["state"] == "applied":
        db.add(AuditLog(action="jellyfin.libraries.reconcile", target_type="customer",
                        target_id=str(customer.id), detail=f"Set {len(desired)} Jellyfin libraries for {account.username}"))
        db.commit()
    if account.provisioning_pending and result["state"] in {"applied", "unchanged"}:
        account.provisioning_pending = False
        db.commit()
    return [f"Jellyfin {account.username}: {result['state']} ({len(desired)} libraries)"]
