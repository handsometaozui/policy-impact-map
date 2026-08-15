from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

DirectionEnum = Literal["利好", "利空", "中性"]
MagnitudeEnum = Literal["强", "中", "弱"]
MechanismEnum = Literal[
    "需求拉动", "订单传导", "原料需求", "成本传导",
    "竞争替代", "供给约束", "合规成本", "其他"
]


class Node(BaseModel):
    id: str
    type: Literal["policy", "segment", "company"]
    label: str
    tier: int = 0
    ticker: Optional[str] = None
    sw_l2: Optional[str] = None
    market_cap: Optional[float] = None


class Edge(BaseModel):
    from_id: str = Field(alias="from")
    to_id: str = Field(alias="to")
    direction: DirectionEnum
    magnitude: MagnitudeEnum
    mechanism: MechanismEnum
    rationale: str = Field(min_length=20, max_length=500)

    model_config = {"populate_by_name": True}


class ImpactGraph(BaseModel):
    policy_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    nodes: list[Node]
    edges: list[Edge]
    warnings: list[str] = []
