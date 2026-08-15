import asyncio
import json
import os
import time
from pathlib import Path

import httpx

LOG_PATH = Path(os.getenv("LOG_DIR", "logs"))


class LLMCallError(Exception):
    pass


class LLMClient:
    def __init__(self, api_key: str, base_url: str, timeout: float = 30.0):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        demo_mode = bool(int(os.getenv("DEMO_MODE", "0")))
        self.timeout = min(timeout, 20.0) if demo_mode else timeout

    async def call(
        self,
        system: str,
        user: str,
        model: str = "deepseek-chat",
        temperature: float = 0.2,
        json_mode: bool = True,
        max_retries: int = 2,
    ) -> str:
        payload: dict = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                t0 = time.monotonic()
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        json=payload,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                elapsed = time.monotonic() - t0
                content: str = data["choices"][0]["message"]["content"]
                self._log(system[:80], user[:80], content[:200], elapsed)
                return content
            except (httpx.HTTPStatusError, httpx.TimeoutException) as exc:
                last_exc = exc
                if attempt < max_retries - 1:
                    await asyncio.sleep(2**attempt)
        raise LLMCallError(
            f"LLM call failed after {max_retries} attempts"
        ) from last_exc

    def _log(self, system: str, user: str, response: str, elapsed: float) -> None:
        LOG_PATH.mkdir(exist_ok=True)
        entry = json.dumps(
            {"system": system, "user": user, "response": response, "elapsed": round(elapsed, 2)},
            ensure_ascii=False,
        )
        with open(LOG_PATH / "llm_call.jsonl", "a", encoding="utf-8") as f:
            f.write(entry + "\n")
