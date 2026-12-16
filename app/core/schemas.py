from pydantic import BaseModel, Field
from typing import Any


class EventCreate(BaseModel):
    event_type: str = Field(min_length=2, max_length=100)
    source: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=2, max_length=2000)
    details: dict[str, Any] = Field(default_factory=dict)


class CaseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=4000)
    priority: str = Field(default="P3", pattern="^(P1|P2|P3|P4)$")
    source_event_id: int | None = None


class TaskCreate(BaseModel):
    case_id: int
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=4000)


class ProposalCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    rationale: str = Field(min_length=3, max_length=4000)
