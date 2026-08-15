import pytest

from app.infra import db


@pytest.fixture
async def seeded(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    await db.init_db()
    for i, (title, source) in enumerate([
        ("关于低空经济发展的意见", "gov_cn"),
        ("新能源汽车购置税公告", "ndrc"),
        ("工业节能降碳通知", "miit"),
    ]):
        await db.save_scraped_policy(
            policy_id=f"scraped_{i}", title=title, issuer="x",
            publish_date=f"2026-05-0{i+1}", url=f"http://x/{i}",
            full_text="正文" * 200, source=source,
        )


@pytest.mark.asyncio
async def test_filter_by_source(seeded):
    result = await db.list_scraped_policies(source="ndrc")
    assert result["total"] == 1
    assert result["items"][0]["title"].startswith("新能源")


@pytest.mark.asyncio
async def test_keyword_search(seeded):
    result = await db.list_scraped_policies(q="低空")
    assert result["total"] == 1


@pytest.mark.asyncio
async def test_pagination(seeded):
    result = await db.list_scraped_policies(page=2, page_size=2)
    assert result["total"] == 3
    assert len(result["items"]) == 1


@pytest.mark.asyncio
async def test_domain_tag_backfill(seeded):
    await db.update_policy_domain_tag("scraped_0", "低空经济")
    result = await db.list_scraped_policies(domain_tag="低空经济")
    assert result["total"] == 1
