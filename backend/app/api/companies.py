from fastapi import APIRouter, Query

from app.infra.db import find_companies_by_name, get_stats

router = APIRouter(prefix="/api", tags=["companies"])


@router.get("/companies/search")
async def search(q: str = Query(min_length=1, max_length=30)):
    return {"items": await find_companies_by_name(q, limit=10)}


@router.get("/stats")
async def stats():
    return await get_stats()
