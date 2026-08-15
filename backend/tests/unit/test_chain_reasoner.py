import json

import pytest

from app.core.chain_reasoner import ChainFailed, ChainReasoner
from app.models.policy import PolicyElements

ELEMENTS = PolicyElements(policy_id="p1", title="低空经济发展指导意见", summary="推动低空经济发展")

GOOD = {
    "domain_tag": "低空经济",
    "segments": [
        {"id": "seg_1", "name": "无人机整机制造", "sw_hint": ["航空装备"], "keywords": ["无人机"]},
        {"id": "seg_2", "name": "飞控系统", "sw_hint": ["军工电子"], "keywords": ["飞控"]},
    ],
    "edges": [
        {"from": "policy", "to": "seg_1", "direction": "利好", "magnitude": "强",
         "mechanism": "需求拉动", "rationale": "政策明确扩大低空空域开放试点，直接拉动无人机整机采购与运营需求。"},
        {"from": "seg_1", "to": "seg_2", "direction": "利好", "magnitude": "中",
         "mechanism": "订单传导", "rationale": "整机放量带动上游飞控系统配套订单增长，形成产业链传导。"},
    ],
}


class FakeLLM:
    def __init__(self, payload):
        self.payload = payload

    async def call(self, **kwargs):
        return json.dumps(self.payload, ensure_ascii=False)


@pytest.mark.asyncio
async def test_valid_chain():
    chain = await ChainReasoner(FakeLLM(GOOD)).reason(ELEMENTS)
    assert chain.domain_tag == "低空经济"
    assert len(chain.segments) == 2
    assert len(chain.edges) == 2


@pytest.mark.asyncio
async def test_filters_unknown_segment_edge():
    bad = json.loads(json.dumps(GOOD))
    bad["edges"].append({"from": "seg_1", "to": "seg_99", "direction": "利好",
                         "magnitude": "弱", "mechanism": "其他",
                         "rationale": "指向未声明环节的边应被过滤掉，不进入最终结果之中。"})
    chain = await ChainReasoner(FakeLLM(bad)).reason(ELEMENTS)
    assert len(chain.edges) == 2  # 非法边被滤


@pytest.mark.asyncio
async def test_no_policy_edge_raises():
    bad = json.loads(json.dumps(GOOD))
    bad["edges"] = [bad["edges"][1]]  # 只留环节间边
    with pytest.raises(ChainFailed):
        await ChainReasoner(FakeLLM(bad)).reason(ELEMENTS)


@pytest.mark.asyncio
async def test_invalid_json_raises():
    class BrokenLLM:
        async def call(self, **kwargs):
            return "not json"

    with pytest.raises(ChainFailed):
        await ChainReasoner(BrokenLLM()).reason(ELEMENTS)
