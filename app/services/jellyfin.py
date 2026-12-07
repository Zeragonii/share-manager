"""Jellyfin library entitlement reconciliation, keyed by stored linked account IDs."""
from functools import wraps
from threading import RLock
from sqlalchemy.orm import joinedload
from ..models import (ACCESS_SUBSCRIPTION_STATES, AuditLog, BillingTier, Customer,
                      Integration, JellyfinAccount, Package, PackageEntitlement, Subscription)
from ..integrations.jellyfin import JellyfinIntegration, JellyfinError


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


@serialized_jellyfin
def reconcile_customer(db, customer: Customer):
    account = db.query(JellyfinAccount).filter(JellyfinAccount.customer_id == customer.id).first()
    if not account:
        return []
    integration = db.get(Integration, account.integration_id)
    if not integration or integration.kind != "jellyfin" or not integration.enabled:
        return []
    if account.is_administrator:
        return ["Jellyfin administrator left unmanaged"]
    desired = set()
    # Exemptions bypass automated entitlements; never strip manually-managed libraries.
    if customer.exempt:
        return ["Jellyfin exempt customer left unmanaged"]
    if not customer.archived and customer.status in ACCESS_SUBSCRIPTION_STATES:
        subscriptions = db.query(Subscription).options(
            joinedload(Subscription.billing_tier).joinedload(BillingTier.package).joinedload(Package.entitlements)
        ).filter(Subscription.customer_id == customer.id).all()
        for sub in subscriptions:
            if sub.status not in ACCESS_SUBSCRIPTION_STATES:
                continue
            for entitlement in sub.billing_tier.package.entitlements:
                if entitlement.integration_id == integration.id and entitlement.resource_type == "library":
                    desired.add(entitlement.resource_id)
    result = JellyfinIntegration(integration.base_url, integration.secret).apply_libraries(
        account.jellyfin_user_id, sorted(desired))
    if result["state"] == "applied":
        db.add(AuditLog(action="jellyfin.libraries.reconcile", target_type="customer",
                        target_id=str(customer.id), detail=f"Set {len(desired)} Jellyfin libraries for {account.username}"))
        db.commit()
    return [f"Jellyfin {account.username}: {result['state']} ({len(desired)} libraries)"]
