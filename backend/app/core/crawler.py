"""多源政策爬虫编排器。"""
from __future__ import annotations

import asyncio
import hashlib

import httpx

from app.core.sources import ALL_SOURCES
from app.core.sources.html_utils import HEADERS, MIN_TEXT_LEN
from app.infra.db import save_scraped_policy

TIMEOUT = 20


def _make_id(url: str) -> str:
    return "scraped_" + hashlib.md5(url.encode()).hexdigest()[:12]


async def crawl(days: int = 3, max_items_per_source: int = 15, delay: float = 1.0) -> int:
    saved = 0
    async with httpx.AsyncClient(headers=HEADERS, timeout=TIMEOUT,
                                 follow_redirects=True) as client:
        for source in ALL_SOURCES:
            try:
                metas = (await source.fetch_list(client, days))[:max_items_per_source]
            except Exception as e:
                print(f"[crawler:{source.source_id}] 列表失败: {e}")
                continue
            print(f"[crawler:{source.source_id}] {len(metas)} 条待抓取")

            for meta in metas:
                try:
                    await asyncio.sleep(delay)
                    full_text = await source.fetch_detail(client, meta.url)
                except Exception as e:
                    print(f"[crawler:{source.source_id}] 详情失败 {meta.url}: {e}")
                    continue
                if len(full_text) < MIN_TEXT_LEN:
                    continue
                await save_scraped_policy(
                    policy_id=_make_id(meta.url),
                    title=meta.title,
                    issuer=meta.issuer or "国务院",
                    publish_date=meta.publish_date,
                    url=meta.url,
                    full_text=full_text,
                    source=source.source_id,
                )
                saved += 1
                print(f"[crawler:{source.source_id}] [ok] {meta.title[:40]}")
    print(f"[crawler] 完成，新增 {saved} 条")
    return saved
