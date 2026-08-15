from io import BytesIO

import docx
from app.core.report_builder import ReportBuilder
from app.models.graph import ImpactGraph
from app.models.policy import PolicyElements


def export_docx(elements: PolicyElements, graph: ImpactGraph) -> bytes:
    md_report = ReportBuilder().build(elements, graph)
    doc = docx.Document()
    doc.core_properties.author = "PolicyGraph AI"

    for line in md_report.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("- "):
            doc.add_paragraph(stripped[2:], style="List Bullet")
        else:
            p = doc.add_paragraph()
            # bold **text**
            if stripped.startswith("**") and "**" in stripped[2:]:
                parts = stripped.split("**")
                for i, part in enumerate(parts):
                    if part:
                        run = p.add_run(part)
                        run.bold = (i % 2 == 1)
            else:
                p.add_run(stripped)

    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()
