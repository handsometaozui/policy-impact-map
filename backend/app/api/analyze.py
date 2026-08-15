import os
import uuid

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.pipeline import Pipeline
from app.infra.db import (
    create_task, delete_task, get_cached, get_scraped_full_text, get_task_text,
    set_cached, update_policy_domain_tag,
)
from app.infra.llm_client import LLMClient

router = APIRouter(prefix="/api", tags=["analyze"])

_pipeline: Pipeline | None = None


def get_pipeline() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        api_key = os.getenv("DEEPSEEK_API_KEY", "")
        base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        timeout = float(os.getenv("LLM_TIMEOUT", "30"))
        llm = LLMClient(api_key=api_key, base_url=base_url, timeout=timeout)
        _pipeline = Pipeline(llm=llm)
    return _pipeline


class AnalyzeRequest(BaseModel):
    text: str = ""
    policy_id: str | None = None


@router.post("/analyze")
async def start_analyze(req: AnalyzeRequest):
    text = req.text.strip() if req.text else ""

    # 爬取政策：前端不传 text，直接用 policy_id 从 DB 查原文
    if len(text) < 200 and req.policy_id:
        text = (await get_scraped_full_text(req.policy_id)) or ""

    if len(text) < 200:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "invalid_input", "message": "政策文本不少于 200 字"}},
        )
    task_id = req.policy_id or str(uuid.uuid4())
    await create_task(task_id, text)
    return {"task_id": task_id}


@router.get("/analyze/{task_id}/stream")
async def stream_analyze(task_id: str):
    text = await get_task_text(task_id)
    if not text:
        text = await get_scraped_full_text(task_id)
    if not text:
        raise HTTPException(status_code=404, detail={"error": {"code": "not_found", "message": "Task not found"}})

    pipeline = get_pipeline()

    async def event_generator():
        try:
            async for event in pipeline.analyze_stream(text):
                if event.phase == "complete":
                    result = event.detail.get("_result")
                    if result and result.elements and result.graph:
                        # 统一用 task_id 作为缓存 key：
                        #   手动输入时 task_id = uuid，与 LLM policy_id 相同；
                        #   爬取政策时 task_id = scraped_xxx，强制覆盖 policy_id，
                        #   确保 DB JOIN 能匹配、前端导航正确。
                        result.elements.policy_id = task_id
                        result.graph.policy_id    = task_id
                        import json as _json
                        try:
                            await set_cached(
                                task_id,
                                result.elements.model_dump_json(),
                                result.graph.model_dump_json(by_alias=True),
                                result.report or "",
                                chain_json=result.chain.model_dump_json(by_alias=True) if result.chain else "",
                                candidates_json=_json.dumps(result.candidates or {}, ensure_ascii=False),
                                domain_tag=result.domain_tag,
                            )
                            # 只有缓存成功才删任务文本，保证失败后可重试
                            await delete_task(task_id)
                            if result.domain_tag:
                                try:
                                    await update_policy_domain_tag(task_id, result.domain_tag)
                                except Exception:
                                    pass  # 手动输入的文本不在 scraped_policies 中，忽略
                        except Exception as cache_err:
                            # 缓存失败不能关闭 SSE 流，记录日志继续
                            print(f"[warn] set_cached failed: {cache_err}")

                safe_detail = {k: v for k, v in event.detail.items() if k != "_result"}
                # 告知前端使用 task_id 导航（而非 LLM 生成的 policy_id）
                if event.phase == "complete":
                    safe_detail["policy_id"] = task_id
                payload = event.model_copy(update={"detail": safe_detail})
                yield f"data: {payload.model_dump_json()}\n\n"
        except Exception as gen_err:
            # event_generator 本身异常时，向前端发错误事件而非直接断连
            import json as _json
            yield f"data: {_json.dumps({'phase':'error','status':'error','progress':0,'detail':{'code':'stream_error','message':str(gen_err)}})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/analyze/{task_id}/result")
async def get_result(task_id: str):
    cached = await get_cached(task_id)
    if not cached:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Result not ready"}},
        )
    return cached


class RefineRequest(BaseModel):
    exclude: list[str] = []
    include_hint: str | None = None


@router.post("/analyze/{task_id}/refine")
async def refine_analyze(task_id: str, req: RefineRequest):
    import json as _json

    from app.core.company_selector import SelectFailed, find_candidates
    from app.infra.db import find_companies_by_name
    from app.models.chain import ChainResult
    from app.models.policy import PolicyElements

    cached = await get_cached(task_id)
    if not cached or not cached.get("chain"):
        raise HTTPException(status_code=404,
                            detail={"error": {"code": "not_found", "message": "无可 refine 的分析结果"}})

    elements = PolicyElements(**cached["elements"])
    chain = ChainResult(**cached["chain"])
    pipeline = get_pipeline()

    candidates = await find_candidates(chain.segments, exclude=req.exclude)
    if req.include_hint:
        extra = await find_companies_by_name(req.include_hint, limit=3)
        for seg_id in candidates:
            known = {c["code"] for c in candidates[seg_id]}
            candidates[seg_id] += [c for c in extra
                                   if c["code"] not in known and c["code"] not in req.exclude]

    try:
        com_nodes, com_edges, warnings = await pipeline.selector.select(elements, chain, candidates)
    except SelectFailed as exc:
        raise HTTPException(status_code=502,
                            detail={"error": {"code": "llm_select_failed", "message": str(exc)}})

    graph = Pipeline._assemble(elements, chain, com_nodes, com_edges, warnings)
    graph.policy_id = task_id
    report = pipeline.builder.build(elements, graph)

    await set_cached(
        task_id,
        elements.model_dump_json(),
        graph.model_dump_json(by_alias=True),
        report,
        chain_json=chain.model_dump_json(by_alias=True),
        candidates_json=_json.dumps(candidates, ensure_ascii=False),
        domain_tag=cached.get("domain_tag", ""),
    )
    return {"graph": _json.loads(graph.model_dump_json(by_alias=True)), "report": report}
