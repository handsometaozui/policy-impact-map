from __future__ import annotations

from app.core.sources.base import PolicyMeta
from app.core.sources.html_utils import decode, extract_article
from app.core.sources.ndrc import parse_list

# miit.gov.cn 为 JS 渲染无法直接解析，按计划替换为生态环境部
LIST_URL = "https://www.mee.gov.cn/zcwj/"


class MeeSource:
    source_id = "mee"

    async def fetch_list(self, client, days: int) -> list[PolicyMeta]:
        resp = await client.get(LIST_URL)
        resp.raise_for_status()
        metas = parse_list(decode(resp.content), LIST_URL, days)
        for m in metas:
            m.issuer = "生态环境部"
        return metas

    async def fetch_detail(self, client, url: str) -> str:
        resp = await client.get(url)
        resp.raise_for_status()
        return extract_article(decode(resp.content))
