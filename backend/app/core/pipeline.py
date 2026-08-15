from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncGenerator, Optional

from app.core.chain_reasoner import ChainFailed, ChainReasoner
from app.core.company_selector import CompanySelector, SelectFailed, find_candidates
from app.core.policy_parser import ParseFailed, PolicyParser
from app.core.report_builder import ReportBuilder
from app.infra.db import list_industries
from app.infra.llm_client import LLMClient
from app.models.chain import ChainResult
from app.models.graph import Edge, ImpactGraph, Node
from app.models.policy import PolicyElements
from app.models.task import SSEEvent


@dataclass
class PipelineResult:
    elements: Optional[PolicyElements] = None
    chain: Optional[ChainResult] = None
    graph: Optional[ImpactGraph] = None
    report: Optional[str] = None
    candidates: Optional[dict] = None
    domain_tag: str = ""
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class Pipeline:
    def __init__(self, llm: LLMClient) -> None:
        self.parser = PolicyParser(llm)
        self.chainer = ChainReasoner(llm)
        self.selector = CompanySelector(llm)
        self.builder = ReportBuilder()

    async def analyze_stream(
        self, policy_text: str
    ) -> AsyncGenerator[SSEEvent, None]:
        try:
            # ── 1. 解析 ──────────────────────────────────────────────────────
            yield SSEEvent(phase="parsing", status="active", progress=0.05,
                           detail={"message": "正在解析政策要点…"})
            try:
                elements = await self.parser.parse(policy_text)
            except ParseFailed as exc:
                yield SSEEvent(phase="error", status="error", progress=0.05,
                               detail={"code": "llm_parse_failed", "message": str(exc)})
                return
            yield SSEEvent(phase="parsing", status="done", progress=0.2,
                           detail={"title": elements.title})

            # ── 2. 产业链推理（开放域）──────────────────────────────────────
            yield SSEEvent(phase="chaining", status="active", progress=0.25,
                           detail={"message": "正在推理产业链传导环节…"})
            try:
                industries = await list_industries()
                chain = await self.chainer.reason(elements, industries)
            except ChainFailed as exc:
                yield SSEEvent(phase="error", status="error", progress=0.25,
                               detail={"code": "llm_chain_failed", "message": str(exc)})
                return
            yield SSEEvent(phase="chaining", status="done", progress=0.45,
                           detail={"domain_tag": chain.domain_tag,
                                   "segments": len(chain.segments)})

            # ── 3. 候选公司检索（本地库，无 LLM）────────────────────────────
            yield SSEEvent(phase="matching", status="active", progress=0.5,
                           detail={"message": "正在 A 股公司库中检索候选…"})
            candidates = await find_candidates(chain.segments)
            total = sum(len(v) for v in candidates.values())
            yield SSEEvent(phase="matching", status="done", progress=0.6,
                           detail={"candidates": total})

            # ── 4. 公司挑选（防幻觉约束）────────────────────────────────────
            yield SSEEvent(phase="selecting", status="active", progress=0.65,
                           detail={"message": "正在从候选中挑选关联公司…"})
            try:
                com_nodes, com_edges, warnings = await self.selector.select(
                    elements, chain, candidates
                )
            except SelectFailed as exc:
                com_nodes, com_edges = [], []
                warnings = [f"公司层推理失败，已降级为环节级图谱：{exc}"]
            yield SSEEvent(phase="selecting", status="done", progress=0.85,
                           detail={"companies": len(com_nodes)})

            graph = self._assemble(elements, chain, com_nodes, com_edges, warnings)

            # ── 5. 报告 ──────────────────────────────────────────────────────
            yield SSEEvent(phase="report", status="active", progress=0.9,
                           detail={"message": "正在生成分析报告…"})
            report = self.builder.build(elements, graph)
            yield SSEEvent(phase="report", status="done", progress=0.95, detail={})

            result = PipelineResult(
                elements=elements, chain=chain, graph=graph, report=report,
                candidates=candidates, domain_tag=chain.domain_tag,
            )
            yield SSEEvent(phase="complete", status="done", progress=1.0,
                           detail={"_result": result,
                                   "policy_id": elements.policy_id,
                                   "domain_tag": chain.domain_tag})

        except Exception as exc:
            yield SSEEvent(phase="error", status="error", progress=0.0,
                           detail={"code": "internal_error", "message": str(exc)})

    @staticmethod
    def _assemble(
        elements: PolicyElements,
        chain: ChainResult,
        com_nodes: list[Node],
        com_edges: list[Edge],
        warnings: list[str],
    ) -> ImpactGraph:
        nodes = [Node(id="policy", type="policy", label=elements.title)]
        nodes += [Node(id=s.id, type="segment", label=s.name) for s in chain.segments]
        nodes += com_nodes
        return ImpactGraph(
            policy_id=elements.policy_id,
            nodes=nodes,
            edges=[*chain.edges, *com_edges],
            warnings=warnings,
        )
