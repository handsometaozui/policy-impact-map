import type { GraphEdge, GraphNode, ImpactGraph } from "../types";

const NODE_BG: Record<string, string> = {
  policy:   "rgba(255,200,100,0.2)",
  industry: "rgba(120,180,255,0.18)",
  company:  "rgba(180,180,180,0.12)",
};
const NODE_BORDER: Record<string, string> = {
  policy:   "#ffc864",
  industry: "#78b4ff",
  company:  "rgba(255,255,255,0.3)",
};
const DIR_COLOR: Record<string, string> = {
  "利好": "var(--color-good)",
  "利空": "var(--color-bad)",
  "中性": "var(--color-neutral)",
};

interface Props {
  graph: ImpactGraph;
  onSelectNode: (n: GraphNode) => void;
  onSelectEdge: (e: GraphEdge) => void;
}

export function GraphPlaceholder({ graph, onSelectNode, onSelectEdge }: Props) {
  const byTier: Record<number, GraphNode[]> = {};
  graph.nodes.forEach((n) => {
    (byTier[n.tier] ??= []).push(n);
  });

  return (
    <div style={{ background: "rgba(0,0,0,0.2)", borderRadius: 8, padding: 24 }}>
      <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        {Object.entries(byTier)
          .sort(([a], [b]) => +a - +b)
          .map(([tier, nodes]) => (
            <div key={tier} style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
              <span style={{ fontSize: 10, color: "var(--color-text-muted)", minWidth: 40 }}>
                Tier {tier}
              </span>
              {nodes.map((node) => (
                <button key={node.id} onClick={() => onSelectNode(node)} style={{
                  padding: "6px 14px", borderRadius: 20, cursor: "pointer",
                  background: NODE_BG[node.type] ?? "rgba(180,180,180,0.12)",
                  border: `1px solid ${NODE_BORDER[node.type] ?? "rgba(255,255,255,0.3)"}`,
                  color: "var(--color-text)", fontSize: 12,
                }}>
                  {node.label}
                </button>
              ))}
            </div>
          ))}
      </div>

      <div style={{ marginTop: 20, borderTop: "1px solid var(--color-border)", paddingTop: 16 }}>
        <div style={{ fontSize: 10, textTransform: "uppercase", color: "var(--color-text-muted)", marginBottom: 8 }}>
          传导边（点击查看详情）
        </div>
        {graph.edges.map((edge, i) => (
          <button key={i} onClick={() => onSelectEdge(edge)} style={{
            display: "block", width: "100%", textAlign: "left",
            padding: "7px 10px", marginBottom: 4, cursor: "pointer",
            background: "rgba(255,255,255,0.03)",
            border: "1px solid var(--color-border)", borderRadius: 4,
            color: "var(--color-text)", fontSize: 11,
          }}>
            {edge.from} → {edge.to}
            <span style={{ marginLeft: 10, color: DIR_COLOR[edge.direction] ?? "#aaa" }}>
              {edge.direction} · {edge.magnitude} · {edge.mechanism}
            </span>
          </button>
        ))}
      </div>
      <div style={{ marginTop: 12, fontSize: 10, color: "var(--color-text-muted)" }}>
        ⬆ Task 13 将替换为 AntV G6 可交互图谱
      </div>
    </div>
  );
}
