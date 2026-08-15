import pytest
from pydantic import ValidationError

from app.models.chain import ChainResult, Segment
from app.models.graph import Edge, Node
from app.models.task import SSEEvent


def test_node_segment_type_and_company_fields():
    seg = Node(id="seg_1", type="segment", label="无人机整机制造")
    assert seg.type == "segment"
    com = Node(id="300750.SZ", type="company", label="宁德时代",
               ticker="300750.SZ", sw_l2="电池", market_cap=11000.0)
    assert com.market_cap == 11000.0


def test_node_industry_type_removed():
    with pytest.raises(ValidationError):
        Node(id="x", type="industry", label="旧类型")


def test_chain_result_parses():
    chain = ChainResult(
        domain_tag="低空经济",
        segments=[Segment(id="seg_1", name="无人机整机制造",
                          sw_hint=["航空装备"], keywords=["无人机"])],
        edges=[Edge(**{"from": "policy", "to": "seg_1", "direction": "利好",
                       "magnitude": "强", "mechanism": "需求拉动",
                       "rationale": "政策直接扩大低空空域开放，拉动整机采购需求增长。"})],
    )
    assert chain.segments[0].sw_hint == ["航空装备"]


def test_sse_new_phases():
    for p in ["parsing", "chaining", "matching", "selecting", "report", "complete", "error"]:
        SSEEvent(phase=p, status="active", progress=0.5)
    with pytest.raises(ValidationError):
        SSEEvent(phase="classifying", status="active", progress=0.1)
