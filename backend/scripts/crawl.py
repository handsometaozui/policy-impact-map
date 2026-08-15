"""
crawl.py — 手动触发 / 定时调用爬虫

Usage (from backend/ directory):
    python scripts/crawl.py              # 近 7 天，最多 20 条
    python scripts/crawl.py --days 3     # 近 3 天
    python scripts/crawl.py --max 10     # 最多 10 条
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from app.infra.db import init_db
from app.core.crawler import crawl


async def main(days: int, max_items: int) -> None:
    await init_db()
    n = await crawl(days=days, max_items_per_source=max_items)
    print(f"\n[ok] 爬取完成，新增 {n} 条政策入库")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7,  help="爬取最近 N 天（默认 7）")
    parser.add_argument("--max",  type=int, default=20, help="最多爬取条数（默认 20）")
    args = parser.parse_args()
    asyncio.run(main(args.days, args.max))
