from __future__ import annotations

import json
from datetime import datetime, timedelta

from app.core.sources.base import PolicyMeta
from app.core.sources.html_utils import decode, extract_article

JSON_URL = "https://www.gov.cn/zhengce/zuixin/ZUIXINZHENGCE.json"


class GovCnSource:
    source_id = "gov_cn"

    async def fetch_list(self, client, days: int) -> list[PolicyMeta]:
        resp = await client.get(JSON_URL)
        resp.raise_for_status()
        items = json.loads(decode(resp.content))
        cutoff = datetime.now() - timedelta(days=days)
        out: list[PolicyMeta] = []
        for item in items:
            date_str = (item.get("DOCRELPUBTIME") or "")[:10]
            url = (item.get("URL") or "").strip()
            title = (item.get("TITLE") or "").strip()
            if not (date_str and url and title):
                continue
            try:
                if datetime.strptime(date_str, "%Y-%m-%d") >= cutoff:
                    out.append(PolicyMeta(title=title, url=url, publish_date=date_str))
            except ValueError:
                continue
        return out

    async def fetch_detail(self, client, url: str) -> str:
        resp = await client.get(url)
        resp.raise_for_status()
        return extract_article(decode(resp.content))
