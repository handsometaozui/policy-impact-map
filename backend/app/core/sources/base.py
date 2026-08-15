from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class PolicyMeta:
    title: str
    url: str
    publish_date: str  # YYYY-MM-DD
    issuer: str = ""


class PolicySource(Protocol):
    source_id: str

    async def fetch_list(self, client, days: int) -> list[PolicyMeta]: ...
    async def fetch_detail(self, client, url: str) -> str: ...
