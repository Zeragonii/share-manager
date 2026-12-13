"""Read-only administrator audit log queries and safe streaming CSV export."""
import csv
import io
from datetime import date, datetime, time

from sqlalchemy import String, cast, or_, select
from sqlalchemy.orm import Session

from ..models import AuditLog, Payment, Subscription, SupportTicket


def audit_query(db: Session, *, q="", action="", actor="", customer_id="", date_from="", date_to=""):
    query = db.query(AuditLog)
    if len(q) > 500 or len(action) > 120 or len(actor) > 120:
        raise ValueError("Search or filter value is too long")
    if q:
        # Treat SQL LIKE metacharacters as literal search text.
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        query = query.filter(or_(*(field.ilike(pattern, escape="\\") for field in (
            AuditLog.action, AuditLog.actor, AuditLog.target_type, AuditLog.target_id, AuditLog.detail,
        ))))
    if action:
        query = query.filter(AuditLog.action == action)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    if customer_id:
        try:
            cid = int(customer_id)
            if not 1 <= cid <= 2147483647:
                raise ValueError()
        except (TypeError, ValueError):
            raise ValueError("Choose a valid customer") from None
        query = query.filter(or_(
            (AuditLog.target_type == "customer") & (AuditLog.target_id == str(cid)),
            (AuditLog.target_type == "subscription") & AuditLog.target_id.in_(
                select(cast(Subscription.id, String)).where(Subscription.customer_id == cid)),
            (AuditLog.target_type == "payment") & AuditLog.target_id.in_(
                select(cast(Payment.id, String)).where(Payment.customer_id == cid)),
            (AuditLog.target_type == "support_ticket") & AuditLog.target_id.in_(
                select(SupportTicket.reference).where(SupportTicket.customer_id == cid)),
        ))
    try:
        start = date.fromisoformat(date_from) if date_from else None
        end = date.fromisoformat(date_to) if date_to else None
    except ValueError:
        raise ValueError("Enter valid dates (YYYY-MM-DD)") from None
    if start and end and start > end:
        raise ValueError("Start date must be on or before end date")
    if start:
        query = query.filter(AuditLog.created_at >= datetime.combine(start, time.min))
    if end:
        query = query.filter(AuditLog.created_at <= datetime.combine(end, time.max))
    return query


def _csv_cell(value):
    if value is None:
        return ""
    value = str(value)
    # Avoid spreadsheet formula injection, including whitespace-prefixed formulas.
    if value.startswith(("\t", "\r", "\n")) or value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def audit_csv_lines(query):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)

    def line(values):
        buffer.seek(0)
        buffer.truncate(0)
        writer.writerow(values)
        return buffer.getvalue()

    yield line(("id", "created_at_utc", "actor", "action", "target_type", "target_id", "detail"))
    for row in query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).yield_per(500):
        yield line((row.id, row.created_at.isoformat() + "Z", _csv_cell(row.actor),
                    _csv_cell(row.action), _csv_cell(row.target_type), _csv_cell(row.target_id),
                    _csv_cell(row.detail)))
