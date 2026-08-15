import json

import pytest

from app.core.company_selector import CompanySelector, SelectFailed
from app.models.chain import ChainResult, Segment
from app.models.graph import Edge
from app.models.policy import PolicyElements

ELEMENTS = PolicyElements(policy_id="p1", title="低空经济发展指导意见", summary="推动低空经济")

CHAIN = ChainResult(
    domain_tag="低空经济",
    segments=[Segment(id="seg_1", name="无人机整机制造", sw_hint=["航空装备"], keywords=["无人机"])],
    edges=[Edge(**{"from": "policy", "to": "seg_1", "direction": "利好", "magnitude": "强",
                   "mechanism": "需求拉动", "rationale": "政策扩大低空空域开放试点，直接拉动无人机整机制造需求。"})],
)

CANDIDATES = {
    "seg_1": [
        {"code": "002526.SZ", "name": "山东矿机", "sw_l1": "工程机械", "sw_l2": "",
         "market_cap": 60.0, "main_business": ""},
        {"code": "300159.SZ", "name": "新研股份", "sw_l1": "航空装备", "sw_l2": "",
         "market_cap": 50.0, "main_business": ""},
    ]
}

PICK = {
    "picks": [
        {"segment_id": "seg_1", "code": "300159.SZ", "direction": "利好", "magnitude": "中",
         "mechanism": "订单传导", "rationale": "公司航空零部件业务直接受益于无人机整机放量带来的配套订单增长。"},
        {"segment_id": "seg_1", "code": "999999.SH", "direction": "利好", "magnitude": "强",
         "mechanism": "需求拉动", "rationale": "这是一个不在候选清单里的编造公司，必须被防幻觉校验过滤掉。"},
    ]
}


class FakeLLM:
    async def call(self, **kwargs):
        return json.dumps(PICK, ensure_ascii=False)


@pytest.mark.asyncio
async def test_select_filters_hallucination():
    nodes, edges, warnings = await CompanySelector(FakeLLM()).select(ELEMENTS, CHAIN, CANDIDATES)
    assert [n.id for n in nodes] == ["300159.SZ"]
    assert nodes[0].type == "company" and nodes[0].ticker == "300159.SZ"
    assert len(edges) == 1 and edges[0].from_id == "seg_1" and edges[0].to_id == "300159.SZ"
    assert any("过滤" in w for w in warnings)


@pytest.mark.asyncio
async def test_select_broken_json_raises():
    class BrokenLLM:
        async def call(self, **kwargs):
            return "oops"

    with pytest.raises(SelectFailed):
        await CompanySelector(BrokenLLM()).select(ELEMENTS, CHAIN, CANDIDATES)
