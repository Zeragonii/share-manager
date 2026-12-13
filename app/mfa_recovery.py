"""Local operator recovery; requires shell access to the trusted app container."""
import argparse
import secrets

from .db import SessionLocal
from .models import AdminSecurity, AuditLog
from .mfa import clear_factor


def main():
    parser = argparse.ArgumentParser(description="Reset local administrator MFA and revoke all existing admin sessions")
    parser.add_argument("--confirm", required=True, choices=["RESET-ADMIN-MFA"])
    parser.parse_args()
    with SessionLocal() as db:
        row = db.get(AdminSecurity, 1, with_for_update=True)
        if row is None:
            row = AdminSecurity(id=1)
            db.add(row)
        clear_factor(row)
        row.session_version = secrets.token_hex(32)
        db.add(AuditLog(actor="local-operator", action="auth.mfa.operator_reset",
                        target_type="authentication", target_id="admin",
                        detail="Local administrator two-factor reset; prior sessions revoked"))
        db.commit()
    print("Administrator MFA reset. Sign in again and re-enrol if desired.")


if __name__ == "__main__":
    main()
