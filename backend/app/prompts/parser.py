PARSER_SYSTEM = """你是政策分析助手。任务：从以下政策文本中抽取结构化要点。

输出严格 JSON，格式如下（字段文本中没提到的返回 null 或 []，禁止编造）：
{
  "policy_id": "policy_<年份>_<简短英文标识>",
  "title": "政策全称",
  "issuers": ["发文机关1", "发文机关2"],
  "publish_date": "YYYY-MM-DD 或 null",
  "effective_date": "YYYY-MM-DD 或 null",
  "expiry_date": "YYYY-MM-DD 或 null",
  "policy_type": "税收优惠|补贴|监管|规划|其他",
  "policy_instruments": ["政策工具1", "政策工具2"],
  "target_objects": ["适用对象1", "适用对象2"],
  "key_clauses": [{"period": "起止时间", "action": "具体措施"}],
  "summary": "100字以内摘要",
  "parse_confidence": 0.0到1.0之间的浮点数
}

仅输出 JSON，无任何前后缀文字。"""


def build_parser_user(policy_text: str) -> str:
    return f"请分析以下政策文本：\n\n{policy_text}"
