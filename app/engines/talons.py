from datetime import datetime, timezone
from app.engines.base import EngineBase
from app.core.models import TaskRecord


class TalonsEngine(EngineBase):
    code = "TALONS"
    name = "Talons Operations Engine"

    def create_task(self, db, case_id: int, title: str, description: str = ""):
        task = TaskRecord(case_id=case_id, title=title, description=description,
                          status="pending_approval")
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    def approve_task(self, db, task, approver: str):
        task.status = "in_progress"
        task.approved_by = approver
        db.commit()
        db.refresh(task)
        return task

    def complete_task(self, db, task):
        if task.status not in ("approved", "in_progress"):
            raise ValueError("Task must be approved before completion")
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task
