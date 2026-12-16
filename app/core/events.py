from sqlalchemy.orm import Session
from app.core.models import AuditEvent


def record_event(
    db: Session,
    event_type: str,
    source: str,
    description: str,
    details: dict | None = None,
):
    event = AuditEvent(
        event_type=event_type,
        source=source,
        description=description,
        details=details or {},
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
