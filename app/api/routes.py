from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.models import AuditEvent, EngineRecord, CaseRecord, TaskRecord, ImprovementProposal
from app.core.schemas import EventCreate, CaseCreate, TaskCreate, ProposalCreate
from app.core.security import require_api_token
from app.core.events import record_event
from app.engines.eagle import EagleEngine
from app.engines.intelligence import IntelligenceEngine
from app.engines.talons import TalonsEngine
from app.engines.evolution import EvolutionEngine

router = APIRouter(dependencies=[Depends(require_api_token)])
eagle = EagleEngine()
intelligence = IntelligenceEngine()
talons = TalonsEngine()
evolution = EvolutionEngine()


@router.get("/core")
def core_status():
    return {"core": "ARTEX CORE V4", "authority": "central", "engines": 4}


@router.get("/engines")
def list_engines(db: Session = Depends(get_db)):
    records = db.query(EngineRecord).order_by(EngineRecord.id).all()
    return {
        "total": len(records),
        "engines": [
            {"code": item.engine_code, "name": item.engine_name,
             "purpose": item.purpose, "status": item.status}
            for item in records
        ],
    }


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    normalized = eagle.normalize_event(payload.model_dump())
    event = record_event(db, normalized["event_type"], normalized["source"],
                         normalized["description"], normalized["details"])
    return {"message": "Event registered by Core", "event_id": event.id}


@router.get("/events")
def list_events(limit: int = 50, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 100))
    events = db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit).all()
    return {
        "total": len(events),
        "events": [
            {"id": e.id, "event_type": e.event_type, "source": e.source,
             "description": e.description, "details": e.details,
             "created_at": e.created_at}
            for e in events
        ],
    }


@router.post("/events/{event_id}/analyze")
def analyze_event(event_id: int, db: Session = Depends(get_db)):
    event = db.get(AuditEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    result = intelligence.analyze_event(event)
    record_event(db, "analysis_completed", "INTELLIGENCE",
                 f"Analysis completed for event {event_id}", result)
    return result


@router.post("/cases", status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, db: Session = Depends(get_db)):
    if payload.source_event_id is not None and not db.get(AuditEvent, payload.source_event_id):
        raise HTTPException(status_code=404, detail="Source event not found")
    case = CaseRecord(**payload.model_dump())
    db.add(case)
    db.commit()
    db.refresh(case)
    record_event(db, "case_created", "CORE", f"Case {case.id} created",
                 {"case_id": case.id, "priority": case.priority})
    return {"case_id": case.id, "status": case.status, "priority": case.priority}


@router.get("/cases")
def list_cases(db: Session = Depends(get_db)):
    cases = db.query(CaseRecord).order_by(CaseRecord.id.desc()).limit(100).all()
    return {"total": len(cases), "cases": [
        {"id": c.id, "title": c.title, "priority": c.priority,
         "status": c.status, "source_event_id": c.source_event_id,
         "created_at": c.created_at} for c in cases
    ]}


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    if not db.get(CaseRecord, payload.case_id):
        raise HTTPException(status_code=404, detail="Case not found")
    task = talons.create_task(db, payload.case_id, payload.title, payload.description)
    record_event(db, "task_created", "TALONS", f"Task {task.id} created",
                 {"task_id": task.id, "case_id": task.case_id})
    return {"task_id": task.id, "status": task.status}


@router.post("/tasks/{task_id}/approve")
def approve_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(TaskRecord, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Task is not awaiting approval")
    updated = talons.approve_task(db, task, "api-admin")
    record_event(db, "task_approved", "CORE", f"Task {task_id} approved",
                 {"task_id": task_id})
    return {"task_id": updated.id, "status": updated.status}


@router.post("/tasks/{task_id}/complete")
def complete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(TaskRecord, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        updated = talons.complete_task(db, task)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    record_event(db, "task_completed", "TALONS", f"Task {task_id} completed",
                 {"task_id": task_id})
    return {"task_id": updated.id, "status": updated.status}


@router.get("/metrics")
def metrics(db: Session = Depends(get_db)):
    return evolution.summarize_metrics(
        db.query(AuditEvent).count(),
        db.query(CaseRecord).count(),
        db.query(TaskRecord).count(),
    )


@router.post("/improvements", status_code=status.HTTP_201_CREATED)
def create_improvement(payload: ProposalCreate, db: Session = Depends(get_db)):
    proposal_data = evolution.validate_proposal(payload.title, payload.rationale)
    proposal = ImprovementProposal(title=proposal_data["title"],
                                    rationale=proposal_data["rationale"],
                                    status="proposed")
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    record_event(db, "improvement_proposed", "EVOLUTION",
                 f"Improvement proposal {proposal.id} created",
                 {"proposal_id": proposal.id})
    return {"proposal_id": proposal.id, "status": proposal.status,
            "requires_human_review": True}
