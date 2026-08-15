from __future__ import annotations

from pydantic import BaseModel

from app.models.graph import Edge


class Segment(BaseModel):
    id: str
    name: str
    sw_hint: list[str] = []
    keywords: list[str] = []


class ChainResult(BaseModel):
    domain_tag: str = ""
    segments: list[Segment]
    edges: list[Edge]
