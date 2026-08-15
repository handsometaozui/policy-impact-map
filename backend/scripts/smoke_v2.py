"""V2 端到端 smoke：真 LLM 跑 3 条政策，验证开放域推理 + 公司真实性。

核心验收：冷门领域（低空经济）也能产出 >=3 条边，且公司节点全部在本地公司库中。
用法：python scripts/smoke_v2.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

CASES = {
    "新能源汽车": """
财政部 税务总局 工业和信息化部关于延续和优化新能源汽车车辆购置税减免政策的公告
一、对购置日期在2024年1月1日至2025年12月31日期间的新能源汽车免征车辆购置税，
其中每辆新能源乘用车免税额不超过3万元。对购置日期在2026年1月1日至2027年12月31日
期间的新能源汽车减半征收车辆购置税，其中每辆新能源乘用车减税额不超过1.5万元。
二、享受车辆购置税减免政策的新能源汽车，是指符合新能源汽车产品技术要求的纯电动汽车、
插电式混合动力（含增程式）汽车、燃料电池汽车。技术要求由工业和信息化部会同有关部门制定。
三、销售方销售新能源汽车时开具发票，按照本公告规定执行减免税政策。
""" * 2,
    "低空经济（冷门验收）": """
国家发展改革委等部门关于推动低空经济高质量发展的指导意见
一、总体目标：到2030年，低空经济规模达到2万亿元，形成一批具有国际竞争力的低空经济企业。
二、扩大低空空域开放。稳步推进低空空域管理改革，在试点城市开放120米以下适飞空域，
简化无人驾驶航空器飞行审批流程，建立空域灵活使用机制。
三、培育低空产业。支持电动垂直起降航空器（eVTOL）研发和适航取证，加快无人机整机、
飞控系统、动力电池、复合材料等产业链关键环节发展，推动低空智联网基础设施建设。
四、拓展应用场景。发展城市空中交通、低空物流配送、应急救援、农林植保等应用，
支持有条件的地区开通低空客运航线和无人机配送航线。
""" * 2,
    "数据要素": """
国家数据局等部门关于印发“数据要素×”三年行动计划的通知
一、到2026年底，数据要素应用广度和深度显著拓展，打造300个以上示范性强的应用场景，
数据产业年均增速超过20%，数据交易规模倍增。
二、支持数据商和第三方专业服务机构发展，培育数据采集、加工、流通、应用全产业链，
发展数据标注、数据清洗、数据治理等专业服务。
三、推动公共数据授权运营，鼓励企业数据开发利用，加快数据基础设施建设，
支持数据中心、算力网络等数字基础设施升级。
""" * 2,
}


async def main() -> None:
    from app.core.pipeline import Pipeline
    from app.infra.db import search_companies
    from app.infra.llm_client import LLMClient

    llm = LLMClient(
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
    )
    pipeline = Pipeline(llm=llm)
    failures: list[str] = []

    for name, text in CASES.items():
        print(f"\n{'=' * 60}\n{name}\n{'=' * 60}")
        result = None
        async for evt in pipeline.analyze_stream(text):
            if evt.phase == "error":
                failures.append(f"{name}: {evt.detail}")
                break
            if evt.phase in ("chaining", "matching", "selecting") and evt.status == "done":
                print(f"  [{evt.phase}] {evt.detail}")
            if evt.phase == "complete":
                result = evt.detail["_result"]
        if result is None:
            continue

        graph = result.graph
        com_nodes = [n for n in graph.nodes if n.type == "company"]
        print(f"  edges={len(graph.edges)}  segments="
              f"{sum(1 for n in graph.nodes if n.type == 'segment')}  companies={len(com_nodes)}")

        if len(graph.edges) < 3:
            failures.append(f"{name}: 边数不足（{len(graph.edges)} < 3）")
        for n in com_nodes:
            hits = await search_companies(keywords=[n.label], limit=3)
            if not any(h["code"] == n.id for h in hits):
                failures.append(f"{name}: 公司节点 {n.id} {n.label} 不在本地库中！")

    print(f"\n{'=' * 60}")
    if failures:
        print("FAIL:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    asyncio.run(main())
