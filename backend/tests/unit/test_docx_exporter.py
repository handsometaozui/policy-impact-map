from datetime import datetime
from io import BytesIO
import docx
from app.export.docx_exporter import export_docx
from app.models.graph import ImpactGraph, Node
from app.models.policy import PolicyElements


def make_elements():
    return PolicyElements(
        policy_id="p1", title="测试政策",
        summary="这是测试摘要",
        issuers=["测试部"], policy_instruments=["测试工具"],
        target_objects=["测试对象"], key_clauses=[],
    )


def make_graph():
    return ImpactGraph(
        policy_id="p1",
        generated_at=datetime(2026, 4, 27),
        nodes=[Node(id="pol:p1", type="policy", label="测试政策", tier=0)],
        edges=[],
        warnings=[],
    )


def test_export_returns_bytes():
    result = export_docx(make_elements(), make_graph())
    assert isinstance(result, bytes)
    assert len(result) > 1000


def test_export_is_valid_docx():
    result = export_docx(make_elements(), make_graph())
    doc = docx.Document(BytesIO(result))
    full_text = " ".join(p.text for p in doc.paragraphs)
    assert "测试政策" in full_text


def test_export_contains_summary():
    result = export_docx(make_elements(), make_graph())
    doc = docx.Document(BytesIO(result))
    full_text = " ".join(p.text for p in doc.paragraphs)
    assert "测试摘要" in full_text
