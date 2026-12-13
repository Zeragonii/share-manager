import csv
import io
from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.main as main
from app.db import Base
from app.models import AuditLog, BillingTier, Customer, Package, Subscription
from app.services.audit import audit_query, audit_csv_lines


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        yield session
    engine.dispose()


def add_event(db, **kwargs):
    row = AuditLog(**{"created_at": datetime(2026, 12, 13, 23, 59, 59, 999999),
                      "actor": "admin", "action": "account_credit.grant", **kwargs})
    db.add(row)
    db.flush()
    return row


def test_filter_search_literal_and_dates(db):
    first = add_event(db, detail="100%_Goodwill")
    add_event(db, detail="100XXGoodwill")
    add_event(db, actor="system", detail="100%_Goodwill")
    add_event(db, action="billing.status", detail="100%_Goodwill")
    add_event(db, created_at=datetime(2026, 12, 14), detail="100%_Goodwill")
    result = audit_query(db, q="%_goodwill", action="account_credit.grant", actor="admin",
                         date_from="2026-12-13", date_to="2026-12-13").all()
    assert [row.id for row in result] == [first.id]


def test_customer_filter_links_subscription_and_excludes_unrelated_target(db):
    customer = Customer(name="Archived", archived=True)
    tier = BillingTier(name="Monthly", price=10, package=Package(name="Media"))
    sub = Subscription(customer=customer, billing_tier=tier)
    db.add_all([customer, sub])
    db.flush()
    direct = add_event(db, target_type="customer", target_id=str(customer.id))
    linked = add_event(db, target_type="subscription", target_id=str(sub.id))
    add_event(db, target_type="integration", target_id=str(customer.id))
    assert {row.id for row in audit_query(db, customer_id=str(customer.id))} == {direct.id, linked.id}


@pytest.mark.parametrize("filters", [
    {"date_from": "garbage"}, {"date_from": "2026-12-14", "date_to": "2026-12-13"},
    {"customer_id": "-1"}, {"customer_id": "not-a-number"}, {"q": "x" * 501},
])
def test_invalid_filters(db, filters):
    with pytest.raises(ValueError):
        audit_query(db, **filters)


def test_csv_all_matching_rows_order_and_formula_safety(db):
    first = add_event(db, detail="normal, multiline\ntext")
    second = add_event(db, detail=" =HYPERLINK(1)")
    add_event(db, actor="system")
    raw = "".join(audit_csv_lines(audit_query(db, actor="admin")))
    rows = list(csv.DictReader(io.StringIO(raw)))
    assert [int(row["id"]) for row in rows] == [second.id, first.id]
    assert rows[0]["detail"] == "' =HYPERLINK(1)"
    assert rows[1]["detail"] == "normal, multiline\ntext"
    assert rows[0]["created_at_utc"].endswith("Z")


def test_page_paginates_stably_and_preserves_filters(db, monkeypatch):
    for i in range(30):
        add_event(db, detail=f"Goodwill {i}")
    add_event(db, actor="system")
    captured = {}
    monkeypatch.setattr(main, "auth", lambda request: None)

    def render(request, template, **context):
        captured.update(context)
        return Response()

    monkeypatch.setattr(main, "render", render)
    response = main.audit_log_page(None, actor="admin", q="Goodwill", page=1, per_page=25, db=db)
    assert response.headers["cache-control"] == "no-store"
    assert captured["total"] == 30 and captured["pages"] == 2
    assert len(captured["rows"]) == 25
    assert captured["rows"][0].detail == "Goodwill 29"
    assert "actor=admin" in captured["next_url"] and "q=Goodwill" in captured["export_url"]
    main.audit_log_page(None, actor="admin", q="Goodwill", page=999, per_page=25, db=db)
    assert captured["page"] == 2 and len(captured["rows"]) == 5
    assert captured["rows"][-1].detail == "Goodwill 0"
    assert captured["next_url"] is None


def test_admin_auth_required_for_page_and_export(db, monkeypatch):
    monkeypatch.setattr(main, "auth", lambda request: RedirectResponse("/login", status_code=303))
    assert main.audit_log_page(None, db=db).headers["location"] == "/login"
    assert main.audit_log_export(None, db=db).headers["location"] == "/login"


def test_export_validates_before_streaming(db, monkeypatch):
    monkeypatch.setattr(main, "auth", lambda request: None)
    with pytest.raises(HTTPException) as exc:
        main.audit_log_export(None, date_to="invalid", db=db)
    assert exc.value.status_code == 400
    response = main.audit_log_export(None, db=db)
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["cache-control"] == "no-store"
    assert "attachment;" in response.headers["content-disposition"]


def test_admin_titles_follow_running_version():
    env = main.templates.env
    context = dict(app_version="9.8.7", admin_open_ticket_count=0)
    for name in ("base.html", "login.html"):
        assert "<title>Share Manager - 9.8.7</title>" in env.get_template(name).render(**context)


def test_audit_template_renders_escaped_details_and_navigation():
    context = dict(app_version="9.8.7", admin_open_ticket_count=0,
                   rows=[SimpleNamespace(id=1, created_at=datetime(2026, 12, 13),
                         actor="admin", action="test", target_type="customer", target_id="1",
                         detail="<script>alert(1)</script>")],
                   total=1, page=1, pages=1, per_page=50,
                   filters=dict(q="", action="", actor="", customer_id="", date_from="", date_to=""),
                   actions=["test"], actors=["admin"], customers=[], customer_names={"1": "Test"},
                   error=None, previous_url=None, next_url=None, export_url="/audit-log/export")
    rendered = main.templates.env.get_template("audit_log.html").render(**context)
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert "View all activity" not in rendered
    assert 'href="/customers/1/history"' in rendered
    assert 'href="/audit-log/export"' in rendered
