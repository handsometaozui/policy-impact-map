from __future__ import annotations

import re

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer":        "https://www.gov.cn/zhengce/zuixin/",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
MIN_TEXT_LEN = 200


def decode(raw: bytes) -> str:
    """尝试 UTF-8 → GBK → Latin-1 依次解码。"""
    for enc in ("utf-8", "gbk", "gb2312", "latin-1"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def strip_html(html: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.S)
    text = re.sub(r"<style[^>]*>.*?</style>",   "", text,  flags=re.S)
    text = re.sub(r"<!--.*?-->",                 "", text,  flags=re.S)
    text = re.sub(r"<[^>]+>",                   "",  text)
    text = re.sub(r"[ \t]+",                    " ", text)
    text = re.sub(r"\n{3,}",                    "\n\n", text)
    return text.strip()


def extract_article(html: str) -> str:
    """从详情页提取正文（多种布局兼容）。"""
    candidates = [
        r'<div[^>]+class="[^"]*pages_content[^"]*"[^>]*>(.*?)</div\s*>',
        r'<div[^>]+id="UCAP-CONTENT"[^>]*>(.*?)</div\s*>',
        r'<div[^>]+class="[^"]*article_box[^"]*"[^>]*>(.*?)</div\s*>',
        r'<div[^>]+class="[^"]*content[^"]*"[^>]*>(.*?)</div\s*>',
    ]
    for pat in candidates:
        m = re.search(pat, html, re.S | re.I)
        if m:
            text = strip_html(m.group(1))
            if len(text) >= MIN_TEXT_LEN:
                return text

    # 兜底：<body>
    body = re.search(r"<body[^>]*>(.*?)</body>", html, re.S | re.I)
    return strip_html(body.group(1) if body else html)


def extract_issuer(html: str) -> str:
    """尝试从页面提取发文机关。"""
    m = re.search(
        r'(发文机关|来\s*源|发布机构)[：:\s]*([^<\n]{2,30})',
        strip_html(html)
    )
    return m.group(2).strip() if m else "国务院"
