import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_list_policies():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/policies")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, dict)
    assert data["total"] >= 1
    assert "title" in data["items"][0]



@pytest.mark.asyncio
async def test_analyze_rejects_short_text():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/analyze", json={"text": "太短了"})
    assert resp.status_code == 400
    assert resp.json()["detail"]["error"]["code"] == "invalid_input"


@pytest.mark.asyncio
async def test_analyze_returns_task_id():
    long_text = "新能源汽车购置税减免政策" * 20
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/analyze", json={"text": long_text})
    assert resp.status_code == 200
    assert "task_id" in resp.json()
