import json

import pytest
from httpx import ASGITransport, AsyncClient

from app.infra import db

CHAIN_JSON = {
    "domain_tag": "低空经济",
    "segments": [{"id": "seg_1", "name": "无人机整机制造", "sw_hint": ["航空装备"], "keywords": ["无人机"]}],
    "edges": [{"from": "policy", "to": "seg_1", "direction": "利好", "magnitude": "强",
               "mechanism": "需求拉动", "rationale": "政策扩大低空空域开放试点，直接拉动无人机整机制造与运营需求。"}],
}
ELEMENTS_JSON = {"policy_id": "p1", "title": "低空经济发展指导意见", "summary": "推动低空经济"}


@pytest.fixture
async def seeded(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    await db.init_db()
    await db.upsert_companies([
        {"code": "300159.SZ", "name": "新研股份", "sw_l1": "航空装备", "sw_l2": "",
         "market_cap": 50.0, "main_business": "", "updated_at": "2026-06-01"},
        {"code": "600893.SH", "name": "航发动力", "sw_l1": "航空装备", "sw_l2": "",
         "market_cap": 1100.0, "main_business": "", "updated_at": "2026-06-01"},
    ])
    await db.set_cached(
        "t1",
        json.dumps(ELEMENTS_JSON, ensure_ascii=False),
        '{"policy_id":"p1","nodes":[],"edges":[]}',
        "old report",
        chain_json=json.dumps(CHAIN_JSON, ensure_ascii=False),
        candidates_json="{}",
        domain_tag="低空经济",
    )


@pytest.mark.asyncio
async def test_refine_excludes_company(seeded, monkeypatch):
    from app.api import analyze as analyze_mod

    class FakeSelectorLLM:
        async def call(self, system, user, **kw):
            # exclude 后候选里不应再出现 600893.SH
            assert "600893.SH" not in user
            return json.dumps({"picks": [
                {"segment_id": "seg_1", "code": "300159.SZ", "direction": "利好",
                 "magnitude": "中", "mechanism": "订单传导",
                 "rationale": "公司航空零部件业务直接受益于无人机整机放量带来的配套订单增长。"}]},
                ensure_ascii=False)

    from app.core.pipeline import Pipeline
    monkeypatch.setattr(analyze_mod, "get_pipeline", lambda: Pipeline(llm=FakeSelectorLLM()))

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.post("/api/analyze/t1/refine",
                                 json={"exclude": ["600893.SH"], "include_hint": None})
    assert resp.status_code == 200
    graph = resp.json()["graph"]
    company_ids = [n["id"] for n in graph["nodes"] if n["type"] == "company"]
    assert company_ids == ["300159.SZ"]


@pytest.mark.asyncio
async def test_refine_missing_cache_404(seeded):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.post("/api/analyze/nope/refine", json={"exclude": []})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_refine_include_hint_reaches_prompt(seeded, monkeypatch):
    """include_hint company (000001.SZ) not in normal candidates must appear in LLM user prompt."""
    from app.api import analyze as analyze_mod
    from app.infra import db

    # Seed a third company with a distinct sw_l1 so find_candidates won't return it normally.
    await db.upsert_companies([
        {"code": "000001.SZ", "name": "平安银行", "sw_l1": "银行", "sw_l2": "",
         "market_cap": 3000.0, "main_business": "", "updated_at": "2026-06-01"},
    ])

    captured_prompt = {}

    class FakeSelectorLLM:
        async def call(self, system, user, **kw):
            captured_prompt["user"] = user
            return json.dumps({"picks": [
                {"segment_id": "seg_1", "code": "300159.SZ", "direction": "利好",
                 "magnitude": "中", "mechanism": "订单传导",
                 "rationale": "direct benefit from UAV orders."}]},
                ensure_ascii=False)

    from app.core.pipeline import Pipeline
    monkeypatch.setattr(analyze_mod, "get_pipeline", lambda: Pipeline(llm=FakeSelectorLLM()))

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.post("/api/analyze/t1/refine",
                                 json={"exclude": [], "include_hint": "平安"})
    assert resp.status_code == 200
    assert "000001.SZ" in captured_prompt["user"]


@pytest.mark.asyncio
async def test_refine_select_failed_returns_502(seeded, monkeypatch):
    """LLM returning invalid JSON causes SelectFailed -> HTTP 502 with llm_select_failed."""
    from app.api import analyze as analyze_mod

    class FakeSelectorLLM:
        async def call(self, system, user, **kw):
            return "not json"

    from app.core.pipeline import Pipeline
    monkeypatch.setattr(analyze_mod, "get_pipeline", lambda: Pipeline(llm=FakeSelectorLLM()))

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.post("/api/analyze/t1/refine",
                                 json={"exclude": [], "include_hint": None})
    assert resp.status_code == 502
    assert resp.json()["detail"]["error"]["code"] == "llm_select_failed"


@pytest.mark.asyncio
async def test_refine_result_reflects_refined_cache(seeded, monkeypatch):
    """After refine, GET /result must return the updated graph (excluded company absent)."""
    from app.api import analyze as analyze_mod

    class FakeSelectorLLM:
        async def call(self, system, user, **kw):
            assert "600893.SH" not in user
            return json.dumps({"picks": [
                {"segment_id": "seg_1", "code": "300159.SZ", "direction": "利好",
                 "magnitude": "中", "mechanism": "订单传导",
                 "rationale": "direct benefit from UAV orders."}]},
                ensure_ascii=False)

    from app.core.pipeline import Pipeline
    monkeypatch.setattr(analyze_mod, "get_pipeline", lambda: Pipeline(llm=FakeSelectorLLM()))

    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        refine_resp = await client.post("/api/analyze/t1/refine",
                                        json={"exclude": ["600893.SH"], "include_hint": None})
        assert refine_resp.status_code == 200
        refine_graph = refine_resp.json()["graph"]

        result_resp = await client.get("/api/analyze/t1/result")
    assert result_resp.status_code == 200
    result_graph = result_resp.json()["graph"]
    # Cached graph must equal the refined graph
    assert result_graph == refine_graph
    # Excluded company must not be among graph nodes
    company_ids = [n["id"] for n in result_graph["nodes"] if n["type"] == "company"]
    assert "600893.SH" not in company_ids
