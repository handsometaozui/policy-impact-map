import json

from app.infra.llm_client import LLMClient
from app.models.chain import ChainResult, Segment
from app.models.graph import Edge
from app.models.policy import PolicyElements
from app.prompts.chain import CHAIN_SYSTEM, build_chain_user


class ChainFailed(Exception):
    pass


class ChainReasoner:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def reason(
        self, elements: PolicyElements, industries: list[str] | None = None
    ) -> ChainResult:
        raw = await self.llm.call(
            system=CHAIN_SYSTEM,
            user=build_chain_user(elements, industries),
            temperature=0.3,
            json_mode=True,
        )
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ChainFailed(f"LLM 输出非 JSON: {exc}") from exc

        if not isinstance(data, dict):
            raise ChainFailed("LLM 输出不是 JSON 对象")

        segments: list[Segment] = []
        for s in data.get("segments") or []:
            try:
                segments.append(Segment(**s))
            except Exception:
                pass
        if not segments:
            raise ChainFailed("未解析出任何产业链环节")

        seg_ids = {s.id for s in segments}
        valid_ids = seg_ids | {"policy"}

        edges: list[Edge] = []
        for e in data.get("edges") or []:
            if not isinstance(e, dict):
                continue
            from_id = e.get("from") or e.get("from_id", "")
            to_id = e.get("to") or e.get("to_id", "")
            if from_id not in valid_ids or to_id not in valid_ids:
                continue
            try:
                edges.append(Edge(**{**e, "from": from_id, "to": to_id}))
            except Exception:
                continue

        if not any(e.from_id == "policy" for e in edges):
            raise ChainFailed("无有效的 policy→segment 边")

        return ChainResult(
            domain_tag=str(data.get("domain_tag") or "")[:12],
            segments=segments,
            edges=edges,
        )
