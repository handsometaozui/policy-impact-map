import asyncio

from fastapi import APIRouter, HTTPException

from app.core.crawler import crawl
from app.infra.db import get_cached, list_scraped_policies

router = APIRouter(prefix="/api/policies", tags=["policies"])
crawl_router = APIRouter(prefix="/api", tags=["crawler"])


@crawl_router.post("/crawl")
async def trigger_crawl():
    asyncio.create_task(crawl(days=7))
    return {"started": True}


@router.get("")
async def list_policies(
    q: str = "", source: str = "", domain_tag: str = "",
    date_from: str = "", date_to: str = "",
    page: int = 1, page_size: int = 20,
):
    """带筛选/搜索/分页的政策列表，含分析状态。"""
    return await list_scraped_policies(
        q=q, source=source, domain_tag=domain_tag,
        date_from=date_from, date_to=date_to, page=page, page_size=page_size,
    )


@router.get("/{policy_id}")
async def get_policy(policy_id: str):
    cached = await get_cached(policy_id)
    if not cached:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found",
                              "message": f"Policy {policy_id} not analyzed yet"}},
        )
    return cached
