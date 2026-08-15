from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel


class SSEEvent(BaseModel):
    phase: Literal["parsing", "chaining", "matching", "selecting", "report", "complete", "error"]
    status: Literal["active", "done", "error"]
    progress: float
    detail: dict[str, Any] = {}


class AnalysisTask(BaseModel):
    task_id: str
    policy_id: Optional[str] = None
    status: Literal["pending", "running", "done", "error"] = "pending"
    error_code: Optional[str] = None
    error_message: Optional[str] = None
