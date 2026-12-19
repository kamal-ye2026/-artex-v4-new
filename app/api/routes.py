from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.core.config import settings
import time, json, urllib.request, urllib.error
from app.core.database import get_db
from app.core.models import AuditEvent,EngineRecord,CaseRecord,TaskRecord,ImprovementProposal,UserRecord
from app.core.schemas import EventCreate,CaseCreate,TaskCreate,ProposalCreate
from app.core.security import require_admin,enforce_same_origin,current_user
from app.core.events import record_event
from app.engines.eagle import EagleEngine
from app.engines.intelligence import IntelligenceEngine
from app.engines.talons import TalonsEngine
from app.engines.evolution import EvolutionEngine
router=APIRouter()
admin=APIRouter(dependencies=[Depends(require_admin),Depends(enforce_same_origin)])
eagle=EagleEngine();intelligence=IntelligenceEngine();talons=TalonsEngine();evolution=EvolutionEngine()
@router.get("/public/engines")
def public_engines(db:Session=Depends(get_db)):
    rows=db.query(EngineRecord).order_by(EngineRecord.id).all()
    return {"total":len(rows),"engines":[{"code":x.engine_code,"name":x.engine_name,"purpose":x.purpose,"status":x.status} for x in rows]}
@router.get("/public/metrics")
def public_metrics(db:Session=Depends(get_db)):
    return evolution.summarize_metrics(db.query(AuditEvent).count(),db.query(CaseRecord).count(),db.query(TaskRecord).count())
@admin.get("/core")
def core_status():return {"core":"ARTEX CORE V4","authority":"central","engines":4}
@admin.get("/engines")
def list_engines(db:Session=Depends(get_db)):return public_engines(db)
@admin.post("/events",status_code=201)
def create_event(payload:EventCreate,db:Session=Depends(get_db)):
    n=eagle.normalize_event(payload.model_dump());e=record_event(db,n["event_type"],n["source"],n["description"],n["details"])
    return {"message":"Event registered by Core","event_id":e.id}
@admin.get("/events")
def list_events(limit:int=50,db:Session=Depends(get_db)):
    rows=db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(max(1,min(limit,100))).all()
    return {"total":len(rows),"events":[{"id":e.id,"event_type":e.event_type,"source":e.source,"description":e.description,"details":e.details,"created_at":e.created_at} for e in rows]}
@admin.post("/events/{event_id}/analyze")
def analyze_event(event_id:int,db:Session=Depends(get_db)):
    e=db.get(AuditEvent,event_id)
    if not e:raise HTTPException(404,"Event not found")
    result=intelligence.analyze_event(e);record_event(db,"analysis_completed","INTELLIGENCE",f"Analysis completed for event {event_id}",result);return result
@admin.post("/cases",status_code=201)
def create_case(payload:CaseCreate,db:Session=Depends(get_db)):
    if payload.source_event_id is not None and not db.get(AuditEvent,payload.source_event_id):raise HTTPException(404,"Source event not found")
    c=CaseRecord(**payload.model_dump());db.add(c);db.commit();db.refresh(c)
    record_event(db,"case_created","CORE",f"Case {c.id} created",{"case_id":c.id,"priority":c.priority})
    return {"case_id":c.id,"status":c.status,"priority":c.priority}
@admin.get("/cases")
def list_cases(db:Session=Depends(get_db)):
    rows=db.query(CaseRecord).order_by(CaseRecord.id.desc()).limit(100).all()
    return {"total":len(rows),"cases":[{"id":c.id,"title":c.title,"priority":c.priority,"status":c.status,"source_event_id":c.source_event_id,"created_at":c.created_at} for c in rows]}
@admin.post("/tasks",status_code=201)
def create_task(payload:TaskCreate,db:Session=Depends(get_db)):
    if not db.get(CaseRecord,payload.case_id):raise HTTPException(404,"Case not found")
    t=talons.create_task(db,payload.case_id,payload.title,payload.description)
    record_event(db,"task_created","TALONS",f"Task {t.id} created",{"task_id":t.id,"case_id":t.case_id})
    return {"task_id":t.id,"status":t.status}
@admin.get("/tasks")
def list_tasks(db:Session=Depends(get_db)):
    rows=db.query(TaskRecord).order_by(TaskRecord.id.desc()).limit(100).all()
    return {"total":len(rows),"tasks":[{"id":t.id,"case_id":t.case_id,"title":t.title,"status":t.status,"approved_by":t.approved_by,"created_at":t.created_at} for t in rows]}
@admin.post("/tasks/{task_id}/approve")
def approve_task(task_id:int,db:Session=Depends(get_db),actor:UserRecord=Depends(require_admin)):
    t=db.get(TaskRecord,task_id)
    if not t:raise HTTPException(404,"Task not found")
    if t.status!="pending_approval":raise HTTPException(409,"Task is not awaiting approval")
    updated=talons.approve_task(db,t,actor.username);record_event(db,"task_approved","CORE",f"Task {task_id} approved",{"task_id":task_id})
    return {"task_id":updated.id,"status":updated.status}
@admin.post("/tasks/{task_id}/complete")
def complete_task(task_id:int,db:Session=Depends(get_db)):
    t=db.get(TaskRecord,task_id)
    if not t:raise HTTPException(404,"Task not found")
    try:updated=talons.complete_task(db,t)
    except ValueError as exc:raise HTTPException(409,str(exc))
    record_event(db,"task_completed","TALONS",f"Task {task_id} completed",{"task_id":task_id})
    return {"task_id":updated.id,"status":updated.status}
@admin.get("/dashboard/summary")
def dashboard_summary(db:Session=Depends(get_db)):
    events=db.query(AuditEvent).order_by(AuditEvent.id.desc()).all()
    tasks=db.query(TaskRecord).all()
    cases_total=db.query(CaseRecord).count()
    proposals_total=db.query(ImprovementProposal).count()
    engines=db.query(EngineRecord).order_by(EngineRecord.id).all()
    completed=sum(1 for task in tasks if task.status=="completed")
    security_types=("intrusion","unauthorized","auth_failed","login_failed","access_denied","security_alert")
    security_events=[event for event in events if any(token in event.event_type.lower() for token in security_types)]
    analysis_total=sum(1 for event in events if event.event_type=="analysis_completed")
    return {
        "generated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "core":{"status":"attention" if security_events else "operational","decision":"مراجعة أمنية مطلوبة" if security_events else "لا توجد أحداث أمنية مسجلة ضمن سجل التدقيق الحالي"},
        "overview":{"events_total":len(events),"cases_total":cases_total,"tasks_total":len(tasks),"engines_total":len(engines)},
        "engines":[
            {"code":"EAGLE","name":"الرصد والاستقبال","value":len(events),"unit":"حدث","meaning":"إجمالي الأحداث المحفوظة في سجل التدقيق"},
            {"code":"INTELLIGENCE","name":"التحليل","value":analysis_total,"unit":"تحليل","meaning":"أحداث التحليل المكتملة والمسجلة"},
            {"code":"TALONS","name":"التنفيذ","value":completed,"unit":"مهمة مكتملة","meaning":"المهام التي حالتها completed","completion_rate":round(completed/len(tasks)*100,1) if tasks else None},
            {"code":"EVOLUTION","name":"التطوير","value":proposals_total,"unit":"مقترح","meaning":"مقترحات التحسين المحفوظة"}
        ],
        "precision":{"latency_ms":None,"analysis_quality_rate":None,"intrusion_events":len(security_events) if security_events else None},
        "data_notes":{"latency_ms":"لا توجد قياسات زمن استجابة محفوظة حتى الآن","analysis_quality_rate":"لا توجد نتائج تقييم مرجعية موثقة","intrusion_events":"لا توجد أحداث أمنية مطابقة مسجلة" if not security_events else "عدد أحداث أمنية مسجلة؛ لا يعني وحده تأكيد اختراق"}
    }
@admin.get("/metrics")
def metrics(db:Session=Depends(get_db)):return evolution.summarize_metrics(db.query(AuditEvent).count(),db.query(CaseRecord).count(),db.query(TaskRecord).count())
@admin.post("/improvements",status_code=201)
def create_improvement(payload:ProposalCreate,db:Session=Depends(get_db)):
    d=evolution.validate_proposal(payload.title,payload.rationale)
    p=ImprovementProposal(title=d["title"],rationale=d["rationale"],status="proposed");db.add(p);db.commit();db.refresh(p)
    record_event(db,"improvement_proposed","EVOLUTION",f"Improvement proposal {p.id} created",{"proposal_id":p.id})
    return {"proposal_id":p.id,"status":p.status,"requires_human_review":True}
@admin.get("/improvements")
def list_improvements(db:Session=Depends(get_db)):
    rows=db.query(ImprovementProposal).order_by(ImprovementProposal.id.desc()).limit(100).all()
    return {"total":len(rows),"proposals":[{"id":p.id,"title":p.title,"rationale":p.rationale,"status":p.status} for p in rows]}
@admin.patch("/engines/{engine_code}/status")
def update_engine_status(engine_code:str,payload:dict,db:Session=Depends(get_db)):
    record=db.query(EngineRecord).filter_by(engine_code=engine_code).first()
    if not record: raise HTTPException(status_code=404,detail="Engine not found")
    new_status=payload.get("status")
    if new_status not in ("registered","active","paused"):
        raise HTTPException(status_code=422,detail="status must be registered, active or paused")
    record.status=new_status
    db.commit()
    record_event(db,"engine_status_changed","CORE",f"Engine {engine_code} status changed",{"engine_code":engine_code,"status":new_status})
    return {"code":record.engine_code,"status":record.status}



def build_dashboard_charts(db: Session, days: int = 30):
    from datetime import datetime, timedelta, timezone
    from collections import Counter

    days = max(7, min(int(days), 90))
    engines = db.query(EngineRecord).order_by(EngineRecord.id).all()
    tasks = db.query(TaskRecord).all()
    events = db.query(AuditEvent).all()
    cases = db.query(CaseRecord).all()
    today = datetime.now(timezone.utc).date()
    period_days = [today - timedelta(days=offset) for offset in range(days - 1, -1, -1)]
    daily_counts = Counter()
    event_types = Counter()
    sources = Counter()
    for event in events:
        created = event.created_at
        if created is not None:
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            day = created.astimezone(timezone.utc).date()
            if day in period_days:
                daily_counts[day] += 1
        event_types[event.event_type or "غير محدد"] += 1
        sources[event.source or "غير محدد"] += 1

    task_groups = [
        ("جديدة / بانتظار الاعتماد", sum(1 for item in tasks if item.status == "pending_approval")),
        ("قيد التنفيذ", sum(1 for item in tasks if item.status in ("approved", "in_progress"))),
        ("مكتملة", sum(1 for item in tasks if item.status == "completed")),
        ("حالات أخرى", sum(1 for item in tasks if item.status not in ("pending_approval", "approved", "in_progress", "completed"))),
    ]
    priority_order = ["P1", "P2", "P3", "P4"]
    priority_counts = Counter((item.priority or "غير محدد") for item in cases)
    priorities = [(key, priority_counts[key]) for key in priority_order]
    for key, value in priority_counts.items():
        if key not in priority_order:
            priorities.append((key, value))

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "period_days": days,
        "assistant": {"available": bool(__import__("os").getenv("OPENROUTER_API_KEY")), "model": __import__("os").getenv("OPENROUTER_MODEL", "openrouter/free") if __import__("os").getenv("OPENROUTER_API_KEY") else None},
        "runtime": collect_runtime_metrics(),
        "critical_alerts": count_critical_alerts(events),
        "demo_seeded": any((event.details or {}).get("seed_batch") == "artex-dashboard-demo-v1" for event in events),
        "engines": [
            {"code": item.engine_code, "name": item.engine_name, "status": item.status}
            for item in engines
        ],
        "tasks": {
            "labels": [item[0] for item in task_groups],
            "values": [item[1] for item in task_groups],
            "total": len(tasks),
        },
        "activity": {
            "labels": [day.isoformat() for day in period_days],
            "values": [daily_counts[day] for day in period_days],
        },
        "event_types": {
            "labels": [item[0] for item in event_types.most_common(8)],
            "values": [item[1] for item in event_types.most_common(8)],
        },
        "case_priorities": {
            "labels": [item[0] for item in priorities],
            "values": [item[1] for item in priorities],
        },
        "sources": {
            "labels": [item[0] for item in sources.most_common(8)],
            "values": [item[1] for item in sources.most_common(8)],
        },
        "totals": {
            "events": len(events),
            "cases": len(cases),
            "tasks": len(tasks),
            "critical_alerts": count_critical_alerts(events),
        },
    }



def collect_runtime_metrics():
    """Return process/container measurements; never fabricate unavailable metrics."""
    import psutil
    from pathlib import Path
    process = psutil.Process()
    cpu_count = max(psutil.cpu_count() or 1, 1)
    cpu_percent = round(min(100.0, max(0.0, process.cpu_percent(interval=0.12) / cpu_count)), 1)
    rss = process.memory_info().rss
    limit_bytes = None
    current_bytes = rss
    try:
        raw_limit = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        raw_current = Path("/sys/fs/cgroup/memory.current").read_text().strip()
        if raw_limit != "max":
            limit_bytes = int(raw_limit)
            current_bytes = int(raw_current)
    except (OSError, ValueError):
        try:
            limit_bytes = int(Path("/sys/fs/cgroup/memory/memory.limit_in_bytes").read_text().strip())
            current_bytes = int(Path("/sys/fs/cgroup/memory/memory.usage_in_bytes").read_text().strip())
            if limit_bytes > 1 << 60:
                limit_bytes = None
                current_bytes = rss
        except (OSError, ValueError):
            limit_bytes = None
            current_bytes = rss
    memory_percent = round(min(100.0, current_bytes / limit_bytes * 100), 1) if limit_bytes else round(process.memory_percent(), 1)
    return {
        "cpu_percent": cpu_percent,
        "memory_percent": memory_percent,
        "memory_used_mb": round(current_bytes / 1024 / 1024, 1),
        "memory_limit_mb": round(limit_bytes / 1024 / 1024, 1) if limit_bytes else None,
        "source": "container_cgroup" if limit_bytes else "process",
        "measured_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    }


def count_critical_alerts(events):
    security_tokens = (
        "intrusion", "unauthorized", "auth_failed", "login_failed",
        "failed_login", "access_denied", "security_alert", "malware",
        "suspicious", "critical",
    )
    count = 0
    for event in events:
        event_type = (event.event_type or "").lower()
        details = event.details if isinstance(event.details, dict) else {}
        severity = str(details.get("severity", details.get("level", ""))).lower()
        if any(token in event_type for token in security_tokens) or severity in ("critical", "high", "حرج", "عالي"):
            count += 1
    return count


@router.get("/public/dashboard/runtime")
def public_dashboard_runtime():
    try:
        return {"available": True, "metrics": collect_runtime_metrics()}
    except Exception:
        return {"available": False, "metrics": {"cpu_percent": None, "memory_percent": None,
                "memory_used_mb": None, "memory_limit_mb": None, "source": "unavailable"}}


class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


_assistant_requests = {}


@router.post("/public/assistant", dependencies=[Depends(enforce_same_origin)])
def public_assistant(payload: AssistantRequest, request: Request):
    import os
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="خدمة ARTEX AI غير مهيأة بعد. أضف OPENROUTER_API_KEY إلى متغيرات Railway.")
    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    recent = [stamp for stamp in _assistant_requests.get(client_ip, []) if now - stamp < 60]
    if len(recent) >= 8:
        raise HTTPException(status_code=429, detail="تم تجاوز الحد المؤقت للرسائل. حاول بعد دقيقة.")
    recent.append(now)
    _assistant_requests[client_ip] = recent
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "أنت مساعد ARTEX باللغة العربية. اشرح واجهة المنظومة والمؤشرات بشكل واضح ومختصر. لا تدّعِ أنك نفذت إجراءات أو قرأت بيانات غير متاحة. لا تطلب كلمات مرور أو مفاتيح أو معلومات سرية، ولا تنفذ أي إجراء؛ أنت مساعد إرشادي للقراءة فقط."},
            {"role": "user", "content": payload.message.strip()},
        ],
        "temperature": 0.3,
        "max_tokens": 350,
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"].strip()
        if not answer:
            raise ValueError("empty model response")
        return {"answer": answer, "model": model}
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise HTTPException(status_code=503, detail="مفتاح خدمة الذكاء الاصطناعي غير صالح أو غير مخوّل.")
        raise HTTPException(status_code=502, detail="تعذر الحصول على رد من خدمة الذكاء الاصطناعي حالياً.")
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="تعذر الاتصال بخدمة ARTEX AI حالياً.")



@router.post("/public/commander", dependencies=[Depends(enforce_same_origin)])
def public_commander(payload: AssistantRequest, request: Request):
    """Provide operational recommendations only; never execute actions."""
    import os

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="قائد ARTEX غير مهيأ. أضف OPENROUTER_API_KEY إلى متغيرات Railway.",
        )

    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    recent = [
        stamp for stamp in _assistant_requests.get(client_ip, [])
        if now - stamp < 60
    ]
    if len(recent) >= 8:
        raise HTTPException(
            status_code=429,
            detail="تم تجاوز الحد المؤقت للرسائل. حاول بعد دقيقة.",
        )
    recent.append(now)
    _assistant_requests[client_ip] = recent

    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "أنت قائد التوصيات التشغيلية لمنظومة ARTEX، وتتحدث بالعربية. "
                    "حلل المعلومات التي يقدمها المستخدم، وافصل بوضوح بين الحقائق "
                    "والافتراضات، ثم اقترح خطوات دفاعية أو إدارية آمنة قابلة للمراجعة "
                    "مع توضيح الأولوية والمخاطر. لا تدّعِ أنك قرأت بيانات النظام أو "
                    "نفذت إجراءً. أنت لا تملك أدوات تنفيذ أو وصولاً مباشراً إلى "
                    "الأنظمة. لا تقترح هجمات أو قصفاً أو اختراقاً أو مراقبة أشخاص "
                    "أو سحب بيانات خاصة. لا تطلب كلمات مرور أو مفاتيح أو أسراراً. "
                    "أي تغيير فعلي يجب أن يتم عبر مسار معتمد ومصرح به وموافقة بشرية."
                ),
            },
            {"role": "user", "content": payload.message.strip()},
        ],
        "temperature": 0.3,
        "max_tokens": 500,
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"].strip()
        if not answer:
            raise ValueError("empty model response")
        return {"commander_decision": answer, "model": model}
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise HTTPException(
                status_code=503,
                detail="مفتاح خدمة الذكاء الاصطناعي غير صالح أو غير مخوّل.",
            )
        raise HTTPException(
            status_code=502,
            detail="تعذر الحصول على رد من قائد ARTEX حالياً.",
        )
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
        raise HTTPException(
            status_code=502,
            detail="تعذر الاتصال بخدمة قائد ARTEX حالياً.",
        )



@router.get("/public/dashboard/charts")
def public_dashboard_charts(days: int = 30, db: Session = Depends(get_db)):
    return build_dashboard_charts(db, days)


@router.post("/public/events", status_code=201, dependencies=[Depends(enforce_same_origin)])
def create_user_event(payload: EventCreate, actor: UserRecord = Depends(current_user), db: Session = Depends(get_db)):
    event = record_event(db, "user_submission", "USER_PORTAL", payload.description, {"actor": actor.username, "submitted_type": payload.event_type, "details": payload.details})
    return {"message": "Event registered", "event_id": event.id}


@admin.get("/dashboard/charts")
def admin_dashboard_charts(days: int = 30, db: Session = Depends(get_db)):
    return build_dashboard_charts(db, days)


@admin.post("/dashboard/seed-demo")
def seed_dashboard_demo(db: Session = Depends(get_db)):
    from datetime import datetime, timedelta, timezone
    from app.core.models import utc_now

    batch = "artex-dashboard-demo-v1"
    existing = db.query(AuditEvent).all()
    if any((event.details or {}).get("seed_batch") == batch for event in existing):
        return {"seeded": False, "message": "بيانات العرض التجريبية موجودة مسبقاً.", "batch": batch}

    now = utc_now()
    engine_statuses = {
        "EAGLE": "active",
        "INTELLIGENCE": "active",
        "TALONS": "active",
        "EVOLUTION": "registered",
    }
    for code, status in engine_statuses.items():
        record = db.query(EngineRecord).filter_by(engine_code=code).first()
        if record:
            record.status = status

    sample_events = [
        ("demo_system_check", "EAGLE", "فحص تجريبي لحالة الاستقبال", 6),
        ("demo_analysis", "INTELLIGENCE", "تحليل تجريبي لبيانات اصطناعية", 5),
        ("demo_case_created", "CORE", "إنشاء حالة عرض تجريبية", 4),
        ("demo_task_approved", "TALONS", "اعتماد مهمة تجريبية", 3),
        ("demo_engine_update", "CORE", "تحديث حالة محرك تجريبي", 2),
        ("demo_task_completed", "TALONS", "إكمال مهمة تجريبية", 1),
        ("demo_dashboard_ready", "EVOLUTION", "تجهيز لوحة المؤشرات التجريبية", 0),
    ]
    event_rows = []
    for event_type, source, description, days_ago in sample_events:
        event_rows.append(AuditEvent(
            event_type=event_type,
            source=source,
            description=description,
            details={"demo": True, "seed_batch": batch},
            created_at=now - timedelta(days=days_ago, hours=2),
        ))
    db.add_all(event_rows)
    db.flush()

    case_rows = []
    for index, title in enumerate([
        "حالة تجريبية: فحص النظام",
        "حالة تجريبية: مراجعة التحليل",
        "حالة تجريبية: متابعة المهام",
        "حالة تجريبية: تحسين الأداء",
    ]):
        case_rows.append(CaseRecord(
            title=title,
            description="سجل اصطناعي للعرض واختبار الرسوم البيانية فقط.",
            priority=["P2", "P3", "P1", "P4"][index],
            status="open",
            source_event_id=event_rows[index].id,
            created_at=now - timedelta(days=6-index),
            updated_at=now,
        ))
    db.add_all(case_rows)
    db.flush()

    task_samples = [
        (0, "مراجعة سجل الأحداث التجريبي", "pending_approval", None, None),
        (0, "التحقق من سلامة المؤشرات", "pending_approval", None, None),
        (1, "تحليل مجموعة بيانات اصطناعية", "in_progress", "demo-admin", None),
        (1, "مراجعة نتائج التحليل", "in_progress", "demo-admin", None),
        (2, "تجهيز ملخص المهام", "completed", "demo-admin", now - timedelta(days=1)),
        (2, "تحديث لوحة المؤشرات", "completed", "demo-admin", now - timedelta(hours=5)),
        (3, "اقتراح تحسين تجريبي", "pending_approval", None, None),
    ]
    for case_index, title, status, approver, completed_at in task_samples:
        db.add(TaskRecord(
            case_id=case_rows[case_index].id,
            title=title,
            description="مهمة اصطناعية لاختبار الواجهة؛ لا تنفذ أي إجراء خارجي.",
            status=status,
            approved_by=approver,
            completed_at=completed_at,
            created_at=now - timedelta(days=(case_index + 1)),
        ))

    db.commit()
    return {
        "seeded": True,
        "batch": batch,
        "events": len(event_rows),
        "cases": len(case_rows),
        "tasks": len(task_samples),
        "message": "تمت إضافة بيانات تجريبية آمنة إلى قاعدة البيانات.",
    }


@admin.post("/action-rules", status_code=201)
def create_action_rule(payload: dict, actor: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    from app.core.models import ActionRule
    name = str(payload.get("name", "")).strip()
    event_type = str(payload.get("event_type", "")).strip()
    action_type = str(payload.get("action_type", "")).strip()
    if len(name) < 3 or len(name) > 120 or len(event_type) < 2 or len(event_type) > 100:
        raise HTTPException(status_code=422, detail="Invalid rule name or event type")
    if action_type not in ("flag_event", "create_review_case"):
        raise HTTPException(status_code=422, detail="Unsupported safe action type")
    rule = ActionRule(name=name, event_type=event_type, action_type=action_type,
                      enabled=bool(payload.get("enabled", True)), created_by=actor.username)
    db.add(rule)
    db.commit()
    db.refresh(rule)
    record_event(db, "action_rule_created", "CORE", f"Action rule {rule.id} created",
                 {"rule_id": rule.id, "event_type": event_type, "action_type": action_type})
    return {"rule_id": rule.id, "name": rule.name, "event_type": rule.event_type,
            "action_type": rule.action_type, "enabled": rule.enabled, "approval_required": True}


@admin.get("/action-rules")
def list_action_rules(db: Session = Depends(get_db)):
    from app.core.models import ActionRule
    rows = db.query(ActionRule).order_by(ActionRule.id.desc()).limit(200).all()
    return {"total": len(rows), "rules": [
        {"id": r.id, "name": r.name, "event_type": r.event_type, "action_type": r.action_type,
         "enabled": r.enabled, "created_by": r.created_by, "created_at": r.created_at} for r in rows]}


@admin.get("/actions")
def list_action_executions(limit: int = 100, db: Session = Depends(get_db)):
    from app.core.models import ActionExecution
    rows = db.query(ActionExecution).order_by(ActionExecution.id.desc()).limit(max(1, min(limit, 200))).all()
    return {"total": len(rows), "actions": [
        {"id": x.id, "rule_id": x.rule_id, "event_id": x.event_id, "status": x.status,
         "approved_by": x.approved_by, "result": x.result, "created_at": x.created_at,
         "executed_at": x.executed_at} for x in rows]}


@admin.post("/actions/{execution_id}/approve")
def approve_action(execution_id: int, actor: UserRecord = Depends(require_admin), db: Session = Depends(get_db)):
    from app.core.models import ActionExecution
    from app.core.actions import approve_and_execute
    execution = db.get(ActionExecution, execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Action execution not found")
    try:
        result = approve_and_execute(db, execution, actor.username)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    record_event(db, "action_executed", "TALONS", f"Approved action {execution_id} executed",
                 {"execution_id": execution_id, "rule_id": execution.rule_id, "event_id": execution.event_id,
                  "approved_by": actor.username, "result": execution.result})
    return {"action_id": result.id, "status": result.status, "result": result.result}


@admin.get("/reports/operations")
def operations_report(db: Session = Depends(get_db)):
    from collections import Counter
    from app.core.models import ActionExecution
    events = db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(500).all()
    tasks = db.query(TaskRecord).all()
    executions = db.query(ActionExecution).all()
    statuses = Counter(x.status for x in executions)
    event_types = Counter(x.event_type for x in events)
    completed = sum(1 for t in tasks if t.status == "completed")
    pending = sum(1 for x in executions if x.status == "pending_approval")
    return {
        "generated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "pipeline": ["raw_data", "signals", "approved_actions", "analysis", "decision"],
        "raw_data": {"events_sampled": len(events), "tasks_total": len(tasks)},
        "statistics": {"event_types": dict(event_types), "tasks_completed": completed,
                       "actions_total": len(executions), "actions_by_status": dict(statuses)},
        "decision": {"status": "review_required" if pending else "informational",
                     "recommendation": "راجع الإجراءات المعلقة قبل اعتمادها." if pending else "لا توجد إجراءات معلقة للموافقة.",
                     "pending_approvals": pending, "automated_external_changes": False},
        "limitations": "توصيات تشغيلية مبنية على قواعد واضحة؛ لا تمثل حكماً استخباراتياً مؤكداً."
    }


@admin.get("/reports/operations.csv")
def export_operations_csv(db: Session = Depends(get_db)):
    import csv
    from io import StringIO
    from fastapi.responses import StreamingResponse
    from app.core.models import ActionExecution
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["record_type", "id", "status_or_type", "source_or_approver", "created_at"])
    for event in db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(1000).all():
        writer.writerow(["event", event.id, event.event_type, event.source, event.created_at])
    for action in db.query(ActionExecution).order_by(ActionExecution.id.desc()).limit(1000).all():
        writer.writerow(["action", action.id, action.status, action.approved_by or "", action.created_at])
    buffer.seek(0)
    return StreamingResponse(iter([buffer.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=artex-operations-report.csv"})

router.include_router(admin)
