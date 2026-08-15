import pytest

from app.infra import db


@pytest.fixture
async def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    await db.init_db()
    await db.upsert_companies([
        {"code": "600519.SH", "name": "贵州茅台", "sw_l1": "食品饮料", "sw_l2": "白酒",
         "market_cap": 21000.0, "main_business": "茅台酒生产销售", "updated_at": "2026-06-01"},
        {"code": "300750.SZ", "name": "宁德时代", "sw_l1": "电力设备", "sw_l2": "电池",
         "market_cap": 11000.0, "main_business": "动力电池系统", "updated_at": "2026-06-01"},
        {"code": "002074.SZ", "name": "国轩高科", "sw_l1": "电力设备", "sw_l2": "电池",
         "market_cap": 400.0, "main_business": "动力锂电池", "updated_at": "2026-06-01"},
        {"code": "600893.SH", "name": "航发动力", "sw_l1": "国防军工", "sw_l2": "航空装备",
         "market_cap": 1100.0, "main_business": "航空发动机", "updated_at": "2026-06-01"},
    ])


@pytest.mark.asyncio
async def test_sw_hint_match_ordered_by_mktcap(tmp_db):
    rows = await db.search_companies(sw_hints=["电力设备-电池"], limit=8)
    codes = [r["code"] for r in rows]
    assert codes == ["300750.SZ", "002074.SZ"]  # 市值降序


@pytest.mark.asyncio
async def test_keyword_fallback(tmp_db):
    rows = await db.search_companies(sw_hints=["不存在的行业"], keywords=["航空发动机"], limit=8)
    assert [r["code"] for r in rows] == ["600893.SH"]


@pytest.mark.asyncio
async def test_exclude(tmp_db):
    rows = await db.search_companies(sw_hints=["电池"], exclude=["300750.SZ"], limit=8)
    assert [r["code"] for r in rows] == ["002074.SZ"]


@pytest.mark.asyncio
async def test_upsert_idempotent(tmp_db):
    n = await db.upsert_companies([
        {"code": "600519.SH", "name": "贵州茅台", "sw_l1": "食品饮料", "sw_l2": "白酒",
         "market_cap": 22000.0, "main_business": "", "updated_at": "2026-06-02"},
    ])
    assert n == 1
    rows = await db.search_companies(sw_hints=["白酒"], limit=8)
    assert rows[0]["market_cap"] == 22000.0
    assert rows[0]["main_business"] == "茅台酒生产销售"  # 空值不覆盖旧主营


@pytest.mark.asyncio
async def test_find_companies_by_name(tmp_db):
    rows = await db.find_companies_by_name("宁德")
    assert rows[0]["code"] == "300750.SZ"


@pytest.mark.asyncio
async def test_cache_v2_roundtrip(tmp_db):
    await db.set_cached(
        "p1", elements_json='{"a":1}', graph_json='{"b":2}', report="r",
        chain_json='{"c":3}', candidates_json='{"d":4}', domain_tag="低空经济",
    )
    cached = await db.get_cached("p1")
    assert cached["chain"] == {"c": 3}
    assert cached["candidates"] == {"d": 4}
    assert cached["domain_tag"] == "低空经济"


@pytest.mark.asyncio
async def test_cache_v2_defaults(tmp_db):
    await db.set_cached("p2", '{"a":1}', '{"b":2}', "r")
    cached = await db.get_cached("p2")
    assert cached["chain"] is None
    assert cached["candidates"] is None


@pytest.mark.asyncio
async def test_analysis_task_roundtrip(tmp_db):
    await db.create_task("t1", "政策全文" * 100)
    assert (await db.get_task_text("t1")).startswith("政策全文")
    await db.delete_task("t1")
    assert await db.get_task_text("t1") is None
