import json

import pytest

from app.core.pipeline import Pipeline
from app.infra import db

PARSE_OUT = {
    "policy_id": "p1", "title": "低空经济发展指导意见",
    "summary": "扩大低空空域开放，推动无人机产业发展",
    "policy_instruments": ["空域开放"], "target_objects": ["无人机企业"],
    "key_clauses": [{"period": "2026年", "action": "开放试点城市低空空域"}],
}
CHAIN_OUT = {
    "domain_tag": "低空经济",
    "segments": [{"id": "seg_1", "name": "无人机整机制造", "sw_hint": ["航空装备"], "keywords": ["无人机"]}],
    "edges": [{"from": "policy", "to": "seg_1", "direction": "利好", "magnitude": "强",
               "mechanism": "需求拉动", "rationale": "政策扩大低空空域开放试点，直接拉动无人机整机制造与运营需求。"}],
}
PICK_OUT = {
    "picks": [{"segment_id": "seg_1", "code": "300159.SZ", "direction": "利好", "magnitude": "中",
               "mechanism": "订单传导", "rationale": "公司航空零部件业务直接受益于无人机整机放量带来的配套订单。"}],
}


class ScriptedLLM:
    """按调用顺序返回 parse → chain → pick。"""

    def __init__(self):
        self.outputs = [PARSE_OUT, CHAIN_OUT, PICK_OUT]
        self.i = 0

    async def call(self, **kwargs):
        out = self.outputs[self.i]
        self.i += 1
        return json.dumps(out, ensure_ascii=False)


@pytest.fixture
async def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    await db.init_db()
    await db.upsert_companies([
        {"code": "300159.SZ", "name": "新研股份", "sw_l1": "航空装备", "sw_l2": "",
         "market_cap": 50.0, "main_business": "", "updated_at": "2026-06-01"},
    ])


@pytest.mark.asyncio
async def test_full_stream_phases_and_graph(tmp_db):
    events = []
    async for evt in Pipeline(llm=ScriptedLLM()).analyze_stream("某政策全文" * 100):
        events.append(evt)

    phases = [e.phase for e in events]
    for p in ["parsing", "chaining", "matching", "selecting", "report", "complete"]:
        assert p in phases
    assert "error" not in phases

    complete = events[-1]
    result = complete.detail["_result"]
    node_types = {n.type for n in result.graph.nodes}
    assert node_types == {"policy", "segment", "company"}
    assert result.domain_tag == "低空经济"
    assert len(result.graph.edges) == 2  # policy→seg + seg→company


@pytest.mark.asyncio
async def test_selector_failure_degrades_to_segment_graph(tmp_db):
    class HalfBrokenLLM(ScriptedLLM):
        async def call(self, **kwargs):
            if self.i == 2:  # 第三次调用（selector）故障
                self.i += 1
                return "not json"
            return await super().call(**kwargs)

    events = [e async for e in Pipeline(llm=HalfBrokenLLM()).analyze_stream("某政策全文" * 100)]
    assert events[-1].phase == "complete"  # 降级不报错
    result = events[-1].detail["_result"]
    assert {n.type for n in result.graph.nodes} == {"policy", "segment"}
    assert any("降级" in w for w in result.graph.warnings)
