import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# 自动加载 backend/.env（开发环境）
load_dotenv(Path(__file__).parent.parent / ".env")  # backend/.env

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.api.analyze import router as analyze_router
from app.api.companies import router as companies_router
from app.api.export import router as export_router
from app.api.policies import crawl_router
from app.api.policies import router as policies_router
from app.core.crawler import crawl
from app.infra.db import init_db, latest_scraped_at


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    scheduler = AsyncIOScheduler()
    scheduler.add_job(crawl, "interval", hours=6, kwargs={"days": 3})
    scheduler.start()

    # 启动补爬：库里最新数据超过 24h 则后台立即跑一次（DEMO_MODE 跳过）
    if not bool(int(os.getenv("DEMO_MODE", "0"))):
        latest = await latest_scraped_at()
        if not latest or datetime.fromisoformat(latest) < datetime.now() - timedelta(hours=24):
            asyncio.create_task(crawl(days=3))

    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="PolicyGraph API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:80", "http://frontend"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(policies_router)
app.include_router(analyze_router)
app.include_router(export_router)
app.include_router(companies_router)
app.include_router(crawl_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "demo_mode": bool(int(os.getenv("DEMO_MODE", "0")))}
