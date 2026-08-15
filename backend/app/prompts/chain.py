from app.models.policy import PolicyElements

CHAIN_SYSTEM = """你是产业政策影响分析专家。任务：给定政策要点，推理该政策影响的产业链环节及传导关系。

严格规则：
1. segments：3~6 个产业链环节，id 依次用 seg_1、seg_2…；name 是具体环节名（如「无人机整机制造」「动力电池」），不是宽泛行业名
2. 每个环节给出：
   - sw_hint：1~2 个行业板块名；若用户消息提供了「行业词表」，必须从词表中原样选取
   - keywords：2~4 个短词（1~3 字，优先选可能出现在上市公司简称里的词，如「锂」「稀土」「水务」）
3. edges：from/to 只能是 "policy" 或已声明的 segment id；必须至少一条 policy→segment 直接边；环节间传导最多二级
4. direction 只能是：利好、利空、中性
5. magnitude 只能是：强、中、弱
6. mechanism 只能是：需求拉动、订单传导、原料需求、成本传导、竞争替代、供给约束、合规成本、其他
7. rationale 60~150 字，结合政策具体条款给出传导逻辑
8. domain_tag：2~6 字的领域标签（如「低空经济」「数据要素」）

输出严格 JSON：
{"domain_tag":"...","segments":[{"id":"seg_1","name":"...","sw_hint":["..."],"keywords":["..."]}],"edges":[{"from":"policy","to":"seg_1","direction":"利好","magnitude":"强","mechanism":"需求拉动","rationale":"..."}]}
仅输出 JSON，无前后缀。"""


def build_chain_user(
    elements: PolicyElements, industries: list[str] | None = None
) -> str:
    clauses = "\n".join(f"  - {c.period or ''}: {c.action}" for c in elements.key_clauses)
    instruments = "、".join(elements.policy_instruments) or "（未指定）"
    targets = "、".join(elements.target_objects) or "（未指定）"
    vocab = (
        f"行业词表（sw_hint 必须从中原样选取）：{'、'.join(industries)}\n\n"
        if industries else ""
    )
    return (
        f"政策标题：{elements.title}\n"
        f"政策摘要：{elements.summary or elements.title}\n"
        f"政策工具：{instruments}\n"
        f"适用对象：{targets}\n"
        f"关键条款：\n{clauses or '  （无）'}\n\n"
        f"{vocab}"
        "请推理产业链传导，输出 JSON。"
    )
