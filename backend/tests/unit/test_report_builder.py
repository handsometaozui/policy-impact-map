from datetime import datetime
from app.core.report_builder import ReportBuilder
from app.models.graph import Edge, ImpactGraph, Node
from app.models.policy import PolicyElements


def make_elements():
    return PolicyElements(
        policy_id="policy_2023_nev_tax",
        title="关于延续和优化新能源汽车车辆购置税减免政策的公告",
        summary="延续2024–2025年全额减免的新能源车购置税政策",
        issuers=["财政部"],
        publish_date="2023-06-19",
        policy_instruments=["免征车辆购置税"],
        target_objects=["新能源汽车"],
        key_clauses=[],
    )


def make_graph():
    return ImpactGraph(
        policy_id="policy_2023_nev_tax",
        generated_at=datetime(2026, 4, 27, 12, 0),
        nodes=[
            Node(id="pol:tax", type="policy", label="新能源车购置税减免", tier=0),
            Node(id="seg:nev_oem", type="segment", label="新能源整车", tier=1),
            Node(id="com:catl", type="company", label="宁德时代", tier=2, ticker="300750.SZ"),
        ],
        edges=[
            Edge(**{
                "from": "pol:tax", "to": "seg:nev_oem",
                "direction": "利好", "magnitude": "强", "mechanism": "需求拉动",
                "rationale": "购置税减免降低终端购车成本约3–5%，预计2024年新能源汽车销量增长15–20%，整车厂直接受益。",
            }),
        ],
        warnings=[],
    )


def test_report_has_policy_title():
    report = ReportBuilder().build(make_elements(), make_graph())
    assert "关于延续和优化" in report


def test_report_has_issuer():
    report = ReportBuilder().build(make_elements(), make_graph())
    assert "财政部" in report


def test_report_has_segment_section():
    report = ReportBuilder().build(make_elements(), make_graph())
    assert "新能源整车" in report
    assert "需求拉动" in report


def test_report_has_company_section():
    report = ReportBuilder().build(make_elements(), make_graph())
    assert "宁德时代" in report


def test_report_has_risk_disclaimer():
    report = ReportBuilder().build(make_elements(), make_graph())
    assert "风险提示" in report
