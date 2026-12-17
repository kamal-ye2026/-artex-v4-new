from datetime import datetime, timezone
from app.core.models import ActionRule, ActionExecution


def queue_matching_actions(db, event):
    """Create approval-gated action records for matching events; never execute inline."""
    rules = db.query(ActionRule).filter_by(event_type=event.event_type, enabled=True).all()
    queued = []
    for rule in rules:
        exists = db.query(ActionExecution).filter_by(rule_id=rule.id, event_id=event.id).first()
        if exists:
            continue
        execution = ActionExecution(
            rule_id=rule.id,
            event_id=event.id,
            status="pending_approval",
            result={"mode": "approval_required", "action_type": rule.action_type},
        )
        db.add(execution)
        queued.append(execution)
    if queued:
        db.commit()
        for execution in queued:
            db.refresh(execution)
    return queued


def approve_and_execute(db, execution, approver):
    """Execute only the built-in, non-destructive administrative actions."""
    if execution.status != "pending_approval":
        raise ValueError("Action is not awaiting approval")
    rule = db.get(ActionRule, execution.rule_id)
    event = db.get(__import__("app.core.models", fromlist=["AuditEvent"]).AuditEvent, execution.event_id)
    if not rule or not event or not rule.enabled:
        raise ValueError("Action rule or source event is unavailable")
    if rule.action_type == "flag_event":
        details = dict(event.details or {})
        details["review_flag"] = True
        details["review_flagged_by"] = approver
        event.details = details
        result = {"event_id": event.id, "review_flag": True}
    elif rule.action_type == "create_review_case":
        from app.core.models import CaseRecord
        case = CaseRecord(
            title=("مراجعة الحدث: " + (event.description or "")[:150]),
            description="حالة مراجعة أنشأها إجراء ARTEX معتمد. المصدر: الحدث رقم " + str(event.id),
            priority="P3",
            status="open",
            source_event_id=event.id,
        )
        db.add(case)
        db.flush()
        result = {"case_id": case.id, "event_id": event.id, "status": "open"}
    else:
        raise ValueError("Unsupported action type")
    execution.status = "completed"
    execution.approved_by = approver
    execution.result = result
    execution.executed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)
    return execution
