import pytest
from httpx import ASGITransport, AsyncClient

from app.infra import db


@pytest.fixture
async def seeded(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    await db.init_db()
    await db.upsert_companies([
        {"code": "300750.SZ", "name": "宁德时代", "sw_l1": "电力设备", "sw_l2": "电池",
         "market_cap": 11000.0, "main_business": "", "updated_at": "2026-06-01"},
    ])


@pytest.mark.asyncio
async def test_company_search(seeded):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.get("/api/companies/search", params={"q": "宁德"})
    assert resp.status_code == 200
    assert resp.json()["items"][0]["code"] == "300750.SZ"


@pytest.mark.asyncio
async def test_stats(seeded):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as client:
        resp = await client.get("/api/stats")
    data = resp.json()
    assert data["companies"] == 1
    assert "policies" in data and "analyzed" in data
