from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.export.docx_exporter import export_docx
from app.infra.db import get_cached
from app.models.graph import ImpactGraph
from app.models.policy import PolicyElements

router = APIRouter(prefix="/api/export", tags=["export"])


@router.post("/{policy_id}/docx")
async def export_policy_docx(policy_id: str):
    cached = await get_cached(policy_id)
    if not cached:
        raise HTTPException(
            status_code=404,
            detail={"error": {"code": "not_found", "message": "Policy not analyzed yet"}},
        )
    try:
        elements = PolicyElements(**cached["elements"])
        graph = ImpactGraph(**cached["graph"])
        docx_bytes = export_docx(elements, graph)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"error": {"code": "export_failed", "message": str(exc)}},
        )
    filename = f"{policy_id}_analysis.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
