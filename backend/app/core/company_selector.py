import json

from app.infra.db import search_companies
from app.infra.llm_client import LLMClient
from app.models.chain import ChainResult, Segment
from app.models.graph import Edge, Node
from app.models.policy import PolicyElements
from app.prompts.selector import SELECTOR_SYSTEM, build_selector_user


class SelectFailed(Exception):
    pass


async def find_candidates(
    segments: list[Segment], exclude: list[str] | None = None
) -> dict[str, list[dict]]:
    """每环节从本地公司库检索 ≤8 家候选。"""
    out: dict[str, list[dict]] = {}
    for seg in segments:
        out[seg.id] = await search_companies(
            sw_hints=seg.sw_hint, keywords=seg.keywords, limit=8, exclude=exclude
        )
    return out


class CompanySelector:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def select(
        self,
        elements: PolicyElements,
        chain: ChainResult,
        candidates: dict[str, list[dict]],
    ) -> tuple[list[Node], list[Edge], list[str]]:
        if not any(candidates.values()):
            return [], [], ["公司库未检索到任何候选，图谱仅含环节层"]

        raw = await self.llm.call(
            system=SELECTOR_SYSTEM,
            user=build_selector_user(elements, chain, candidates),
            temperature=0.3,
            json_mode=True,
        )
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SelectFailed(f"LLM 输出非 JSON: {exc}") from exc

        if not isinstance(data, dict):
            raise SelectFailed("LLM 输出不是 JSON 对象")

        by_code = {c["code"]: c for cands in candidates.values() for c in cands}
        seg_ids = {s.id for s in chain.segments}

        nodes: list[Node] = []
        edges: list[Edge] = []
        seen: set[str] = set()
        seen_pairs: set[tuple[str, str]] = set()
        filtered = 0

        picks = data.get("picks") or []
        if not isinstance(picks, list):
            raise SelectFailed("picks 不是列表")

        for p in picks:
            if not isinstance(p, dict):
                filtered += 1
                continue

            code = p.get("code", "")
            seg_id = p.get("segment_id", "")
            # 防幻觉核心约束：code 必须在候选清单中
            if code not in by_code or seg_id not in seg_ids:
                filtered += 1
                continue
            if (seg_id, code) in seen_pairs:
                continue
            try:
                edge = Edge(**{
                    "from": seg_id, "to": code,
                    "direction": p.get("direction"), "magnitude": p.get("magnitude"),
                    "mechanism": p.get("mechanism"), "rationale": p.get("rationale", ""),
                })
            except Exception:
                filtered += 1
                continue
            edges.append(edge)
            seen_pairs.add((seg_id, code))
            if code not in seen:
                c = by_code[code]
                nodes.append(Node(
                    id=code, type="company", label=c["name"], ticker=code,
                    sw_l2=c.get("sw_l2") or c.get("sw_l1"),
                    market_cap=c.get("market_cap"),
                ))
                seen.add(code)

        warnings: list[str] = []
        if filtered:
            warnings.append(f"已过滤 {filtered} 条不合法公司推理（防幻觉校验）")
        if not nodes:
            warnings.append("LLM 未从候选中选出公司，图谱仅含环节层")
        return nodes, edges, warnings
