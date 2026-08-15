import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch
from app.infra.llm_client import LLMClient, LLMCallError


@pytest.mark.asyncio
async def test_call_returns_content():
    client = LLMClient(api_key="test-key", base_url="https://api.deepseek.com/v1")
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"choices": [{"message": {"content": '{"title": "test"}'}}]}
    mock_resp.raise_for_status = MagicMock()
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock, return_value=mock_resp):
        result = await client.call(system="sys", user="user", json_mode=True)
    assert result == '{"title": "test"}'


@pytest.mark.asyncio
async def test_call_retries_on_timeout():
    client = LLMClient(api_key="test-key", base_url="https://api.deepseek.com/v1")
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"choices": [{"message": {"content": "ok"}}]}
    mock_resp.raise_for_status = MagicMock()
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock,
               side_effect=[httpx.TimeoutException("timeout"), mock_resp]):
        result = await client.call(system="s", user="u", max_retries=2)
    assert result == "ok"


@pytest.mark.asyncio
async def test_call_raises_after_max_retries():
    client = LLMClient(api_key="test-key", base_url="https://api.deepseek.com/v1")
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock,
               side_effect=httpx.TimeoutException("timeout")):
        with pytest.raises(LLMCallError):
            await client.call(system="s", user="u", max_retries=2)
