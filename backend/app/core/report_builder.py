from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.models.graph import ImpactGraph
from app.models.policy import PolicyElements

TEMPLATE_DIR = Path(__file__).parent.parent / "export" / "templates"


class ReportBuilder:
    def __init__(self) -> None:
        self._env = Environment(
            loader=FileSystemLoader(str(TEMPLATE_DIR)),
            keep_trailing_newline=True,
        )

    def build(self, elements: PolicyElements, graph: ImpactGraph) -> str:
        template = self._env.get_template("report.j2")
        labels = {n.id: n.label for n in graph.nodes}
        return template.render(elements=elements, graph=graph, labels=labels)
