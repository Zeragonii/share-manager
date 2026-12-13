from datetime import datetime
from urllib.parse import unquote_plus

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.main as main
from app.db import Base
from app.models import AuditLog, BillingTier, Customer, Package, Payment, ReferralCreditEntry, Subscription
from app.services.referrals import credit_balance


@pytest.fixture
def accounts(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(main, "auth", lambda request: None)
    with sessionmaker(bind=engine, autoflush=False)() as db:
        package = Package(name="Media")
        basic = BillingTier(name="Basic", price=10, interval_unit="month", interval_count=1,
                            referral_redeem_cost=100, package=package)
        premium = BillingTier(name="Premium yearly", price=150, interval_unit="year", interval_count=1,
                              referral_redeem_cost=150, package=package)
        disabled = BillingTier(name="Disabled", price=5, interval_unit="month", interval_count=1,
                               referral_redeem_cost=0, package=package)
        customers = [Customer(name=name) for name in ("Basic", "Premium", "Disabled", "No tier", "Archived", "Historical")]
        customers[4].archived = True
        for i, tier, status in [(0, basic, "active"), (1, premium, "suspended"), (2, disabled, "active"),
                                (4, basic, "active"), (5, basic, "cancelled")]:
            db.add(Subscription(customer=customers[i], billing_tier=tier, status=status,
                                current_period_end=datetime(2030, 1, 1)))
        db.add_all(customers)
        db.commit()
        yield db, [c.id for c in customers]
    engine.dispose()


def grant(db, ids, action, credits="", reason="Goodwill"):
    return main.bulk_customers(None, customer_ids=ids, action=action, credits=credits,
                               reason=reason, db=db)


def test_fixed_grant_includes_no_tier_but_not_archived_and_deduplicates(accounts):
    db, ids = accounts
    response = grant(db, ids + [ids[0], 99999], "grant_credits", "25")
    assert response.status_code == 303
    assert "Granted 125 account credits to 5 customer(s); 2 skipped" in unquote_plus(response.headers["location"])
    assert [credit_balance(db, i) for i in ids] == [25, 25, 25, 25, 0, 25]
    assert db.query(ReferralCreditEntry).filter_by(kind="admin_grant").count() == 5
    assert db.query(AuditLog).filter_by(action="account_credit.grant").count() == 5
    assert db.query(Payment).count() == 0


def test_month_grant_uses_current_tier_and_does_not_extend_billing(accounts):
    db, ids = accounts
    response = grant(db, ids, "grant_month_credits", "999")
    assert "Granted 250 account credits to 2 customer(s); 4 skipped" in unquote_plus(response.headers["location"])
    assert [credit_balance(db, i) for i in ids] == [100, 150, 0, 0, 0, 0]
    assert all(s.current_period_end == datetime(2030, 1, 1) for s in db.query(Subscription))
    assert db.query(ReferralCreditEntry).filter_by(kind="admin_grant").count() == 2
    assert db.query(AuditLog).filter_by(action="account_credit.grant").count() == 2
    assert db.query(Payment).count() == 0


@pytest.mark.parametrize("action,credits,reason", [
    ("grant_credits", "0", "Goodwill"), ("grant_credits", "-3", "Goodwill"),
    ("grant_credits", "1.5", "Goodwill"), ("grant_credits", "2147483648", "Goodwill"),
    ("grant_credits", "10", "  "), ("grant_month_credits", "", ""),
    ("grant_month_credits", "", "x" * 501),
])
def test_invalid_grants_are_rejected(accounts, action, credits, reason):
    db, ids = accounts
    response = grant(db, ids, action, credits, reason)
    assert "error=" in response.headers["location"]
    assert db.query(ReferralCreditEntry).count() == 0
    assert db.query(AuditLog).count() == 0


def test_month_without_eligible_customers(accounts):
    db, ids = accounts
    response = grant(db, ids[2:], "grant_month_credits")
    assert "error=" in response.headers["location"]
    assert db.query(ReferralCreditEntry).count() == 0


def test_failed_grant_rolls_back_earlier_grants(accounts, monkeypatch):
    db, ids = accounts
    original = main.grant_account_credits

    def fail_second(db, customer, **kwargs):
        if customer.id == ids[1]:
            raise ValueError("simulated failure")
        return original(db, customer, **kwargs)

    monkeypatch.setattr(main, "grant_account_credits", fail_second)
    response = grant(db, ids[:2], "grant_credits", "10")
    assert "error=" in response.headers["location"]
    assert db.query(ReferralCreditEntry).count() == 0
    assert db.query(AuditLog).count() == 0
