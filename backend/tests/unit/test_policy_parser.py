import json
import pytest
from unittest.mock import AsyncMock
from app.core.policy_parser import ParseFailed, PolicyParser
from app.infra.llm_client import LLMClient

VALID_RESPONSE = json.dumps({
    "policy_id": "policy_2023_nev_tax",
    "title": "关于延续和优化新能源汽车车辆购置税减免政策的公告",
    "issuers": ["财政部", "税务总局"],
    "publish_date": "2023-06-19",
    "effective_date": "2024-01-01",
    "expiry_date": "2027-12-31",
    "policy_type": "税收优惠",
    "policy_instruments": ["免征车辆购置税", "减半征收"],
    "target_objects": ["新能源汽车", "纯电动", "插电混动"],
    "key_clauses": [
        {"period": "2024-01-01/2025-12-31", "action": "免征（单车≤3万元）"},
        {"period": "2026-01-01/2027-12-31", "action": "减半（单车≤1.5万元）"}
    ],
    "summary": "延续2024–2025年全额减免、2026–2027年减半的新能源车购置税政策",
    "parse_confidence": 0.92
}, ensure_ascii=False)


@pytest.mark.asyncio
async def test_parse_returns_policy_elements():
    client = AsyncMock(spec=LLMClient)
    client.call.return_value = VALID_RESPONSE
    result = await PolicyParser(client).parse("新能源汽车购置税减免政策全文...")
    assert result.title.startswith("关于延续")
    assert result.parse_confidence == 0.92
    assert "新能源汽车" in result.target_objects


@pytest.mark.asyncio
async def test_parse_raises_on_invalid_json():
    client = AsyncMock(spec=LLMClient)
    client.call.return_value = "not json at all"
    with pytest.raises(ParseFailed):
        await PolicyParser(client).parse("some text")


@pytest.mark.asyncio
async def test_parse_truncates_long_input():
    client = AsyncMock(spec=LLMClient)
    client.call.return_value = VALID_RESPONSE
    long_text = "新能源汽车" * 2000  # >10000 chars
    await PolicyParser(client).parse(long_text)
    call_args = client.call.call_args
    user_prompt = call_args.kwargs.get("user") or call_args.args[1]
    assert len(user_prompt) <= 6500  # truncated + prompt wrapper
