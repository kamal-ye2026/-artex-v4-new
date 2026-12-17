from datetime import datetime, timezone
from sqlalchemy import DateTime, Integer, String, Text, JSON, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

def utc_now(): return datetime.now(timezone.utc)

class UserRecord(Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    username: Mapped[str]=mapped_column(String(80),unique=True,index=True)
    password_hash: Mapped[str]=mapped_column(String(256))
    role: Mapped[str]=mapped_column(String(20),default="user")
    is_active: Mapped[bool]=mapped_column(Boolean,default=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)

class LoginSession(Base):
    __tablename__="login_sessions"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    token_hash: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    expires_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)

class AuditEvent(Base):
    __tablename__="audit_events"
    id: Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    event_type: Mapped[str]=mapped_column(String(100),index=True)
    source: Mapped[str]=mapped_column(String(100),index=True)
    description: Mapped[str]=mapped_column(Text)
    details: Mapped[dict]=mapped_column(JSON,default=dict)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now,index=True)

class EngineRecord(Base):
    __tablename__="engine_registry"
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    engine_code: Mapped[str]=mapped_column(String(50),unique=True,index=True)
    engine_name: Mapped[str]=mapped_column(String(120))
    purpose: Mapped[str]=mapped_column(String(240))
    status: Mapped[str]=mapped_column(String(30),default="registered")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)

class CaseRecord(Base):
    __tablename__="cases"
    id: Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    title: Mapped[str]=mapped_column(String(200))
    description: Mapped[str]=mapped_column(Text)
    priority: Mapped[str]=mapped_column(String(20),default="P3")
    status: Mapped[str]=mapped_column(String(30),default="open")
    source_event_id: Mapped[int|None]=mapped_column(ForeignKey("audit_events.id"),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now,onupdate=utc_now)

class TaskRecord(Base):
    __tablename__="tasks"
    id: Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    case_id: Mapped[int]=mapped_column(ForeignKey("cases.id"),index=True)
    title: Mapped[str]=mapped_column(String(200))
    description: Mapped[str]=mapped_column(Text,default="")
    status: Mapped[str]=mapped_column(String(30),default="pending_approval")
    approved_by: Mapped[str|None]=mapped_column(String(100),nullable=True)
    completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)

class ImprovementProposal(Base):
    __tablename__="improvement_proposals"
    id: Mapped[int]=mapped_column(Integer,primary_key=True,index=True)
    title: Mapped[str]=mapped_column(String(200))
    rationale: Mapped[str]=mapped_column(Text)
    status: Mapped[str]=mapped_column(String(30),default="proposed")
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=utc_now)


class ActionRule(Base):
    __tablename__ = "action_rules"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    action_type: Mapped[str] = mapped_column(String(60))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ActionExecution(Base):
    __tablename__ = "action_executions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("action_rules.id"), index=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("audit_events.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_approval", index=True)
    approved_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
