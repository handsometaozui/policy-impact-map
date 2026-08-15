from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class KeyClause(BaseModel):
    period: Optional[str] = None  # LLM 有时返回 null，允许空
    action: str


class PolicyElements(BaseModel):
    policy_id: str
    title: str
    issuers: list[str] = []
    publish_date: Optional[str] = None
    effective_date: Optional[str] = None
    expiry_date: Optional[str] = None
    policy_type: Optional[str] = None
    policy_instruments: list[str] = []
    target_objects: list[str] = []
    key_clauses: list[KeyClause] = []
    summary: str = ""
    parse_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
