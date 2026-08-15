from pathlib import Path

from app.core.sources.ndrc import parse_list

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_ndrc_parse_list():
    html = (FIXTURES / "ndrc_list.html").read_text(encoding="utf-8", errors="ignore")
    items = parse_list(html, "https://www.ndrc.gov.cn/xxgk/zcfb/tz/index.html", days=3650)
    assert len(items) >= 5
    first = items[0]
    assert first.url.startswith("https://")
    assert len(first.publish_date) == 10


def test_mee_parse_list():
    html = (FIXTURES / "mee_list.html").read_text(encoding="utf-8", errors="ignore")
    items = parse_list(html, "https://www.mee.gov.cn/zcwj/", days=3650)
    assert len(items) >= 5
