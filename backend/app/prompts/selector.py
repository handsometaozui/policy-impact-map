from app.models.chain import ChainResult
from app.models.policy import PolicyElements

SELECTOR_SYSTEM = """你是行业研究员。给定政策摘要、产业链环节及各环节的候选上市公司清单，从候选中挑选受影响最直接的公司。

严格规则：
1. 每个环节挑 0~4 家；code 只能用候选清单中出现的公司代码，禁止编造
2. 无合适公司的环节可以不挑，禁止凑数
3. direction ∈ 利好/利空/中性；magnitude ∈ 强/中/弱；mechanism ∈ 需求拉动/订单传导/原料需求/成本传导/竞争替代/供给约束/合规成本/其他
4. rationale 40~120 字，说明该公司业务与环节及政策的具体关联

输出严格 JSON：
{"picks":[{"segment_id":"seg_1","code":"300750.SZ","direction":"利好","magnitude":"强","mechanism":"需求拉动","rationale":"..."}]}
仅输出 JSON，无前后缀。"""


def build_selector_user(
    elements: PolicyElements, chain: ChainResult, candidates: dict[str, list[dict]]
) -> str:
    blocks: list[str] = []
    for seg in chain.segments:
        cands = candidates.get(seg.id, [])
        if not cands:
            continue
        lines = "\n".join(
            f'    - {c["code"]} {c["name"]}（{c.get("sw_l1") or "行业未知"}，'
            f'市值{c.get("market_cap") or 0:.0f}亿）'
            for c in cands
        )
        blocks.append(f'  环节 {seg.id}「{seg.name}」候选：\n{lines}')
    return (
        f"政策摘要：{elements.summary or elements.title}\n\n"
        "各环节候选公司（code 只能从中选）：\n"
        + "\n".join(blocks)
        + "\n\n请挑选并输出 JSON。"
    )
