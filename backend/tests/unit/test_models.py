import pytest
from pydantic import ValidationError
from app.models.graph import Edge, ImpactGraph, Node


def test_edge_direction_enum_rejects_invalid():
    with pytest.raises(ValidationError):
        Edge(**{"from": "pol:x", "to": "ind:y",
                "direction": "飞涨",
                "magnitude": "强", "mechanism": "需求拉动",
                "rationale": "x" * 60})


def test_edge_rationale_min_length():
    with pytest.raises(ValidationError):
        Edge(**{"from": "pol:x", "to": "ind:y",
                "direction": "利好", "magnitude": "强",
                "mechanism": "需求拉动", "rationale": "太短"})


def test_valid_edge():
    edge = Edge(**{
        "from": "pol:tax", "to": "ind:nev_oem",
        "direction": "利好", "magnitude": "强", "mechanism": "需求拉动",
        "rationale": "购置税减免降低终端购车成本约3–5%，预计2024年新能源汽车销量增长15–20%，整车厂直接受益。",
    })
    assert edge.direction == "利好"
    assert edge.from_id == "pol:tax"


def test_impact_graph_valid():
    graph = ImpactGraph(
        policy_id="p1",
        nodes=[Node(id="pol:tax", type="policy", label="测试政策", tier=0)],
        edges=[],
        warnings=[],
    )
    assert graph.policy_id == "p1"
    assert len(graph.nodes) == 1
