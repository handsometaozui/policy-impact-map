from __future__ import annotations

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from app.core.sources.base import PolicyMeta
from app.core.sources.html_utils import decode, extract_article

LIST_URL = "https://www.ndrc.gov.cn/xxgk/zcfb/tz/index.html"
# 列表项形如：<a href="./202606/t20260601_xxxx.html" title="关于…的通知">…</a> …<span>2026/06/01</span>
ITEM_RE = re.compile(
    r'<a[^>]+href="([^"]+\.html)"[^>]*(?:title="([^"]+)")?[^>]*>([^<]*)</a>'
    r'[\s\S]{0,200}?(\d{4})[/-](\d{2})[/-](\d{2})',
)


def parse_list(html: str, base_url: str, days: int) -> list[PolicyMeta]:
    cutoff = datetime.now() - timedelta(days=days)
    out: list[PolicyMeta] = []
    for m in ITEM_RE.finditer(html):
        href, title_attr, text, y, mo, d = m.groups()
        title = (title_attr or text or "").strip()
        if len(title) < 8:
            continue
        date_str = f"{y}-{mo}-{d}"
        try:
            if datetime.strptime(date_str, "%Y-%m-%d") < cutoff:
                continue
        except ValueError:
            continue
        out.append(PolicyMeta(title=title, url=urljoin(base_url, href),
                              publish_date=date_str, issuer="国家发展改革委"))
    return out


class NdrcSource:
    source_id = "ndrc"

    async def fetch_list(self, client, days: int) -> list[PolicyMeta]:
        resp = await client.get(LIST_URL)
        resp.raise_for_status()
        return parse_list(decode(resp.content), LIST_URL, days)

    async def fetch_detail(self, client, url: str) -> str:
        resp = await client.get(url)
        resp.raise_for_status()
        return extract_article(decode(resp.content))
