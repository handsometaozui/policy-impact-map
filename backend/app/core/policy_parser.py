import json

from app.infra.llm_client import LLMClient
from app.models.policy import PolicyElements
from app.prompts.parser import PARSER_SYSTEM, build_parser_user

MAX_INPUT_CHARS = 6000  # 首4000 + 尾2000


class ParseFailed(Exception):
    pass


class PolicyParser:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def parse(self, policy_text: str) -> PolicyElements:
        text = self._truncate(policy_text)
        last_exc: Exception | None = None
        for _ in range(2):  # LLM 偶发输出非法 JSON（如未转义引号），重试一次
            raw = await self.llm.call(
                system=PARSER_SYSTEM,
                user=build_parser_user(text),
                temperature=0.2,
                json_mode=True,
            )
            try:
                data = json.loads(raw)
                return PolicyElements(**data)
            except Exception as exc:
                last_exc = exc
        raise ParseFailed(f"Parser output invalid: {last_exc}") from last_exc

    @staticmethod
    def _truncate(text: str) -> str:
        if len(text) <= MAX_INPUT_CHARS:
            return text
        return text[:4000] + "\n...[已截取中段]...\n" + text[-2000:]
