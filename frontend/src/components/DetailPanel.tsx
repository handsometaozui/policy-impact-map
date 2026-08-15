import type { GraphEdge, GraphNode } from "../types";

// [bg, textColor] — A 股约定：利好红、利空绿
const DIR_STYLE: Record<string, [string, string]> = {
  "利好": ["rgba(255,91,92,0.15)",  "#ff8a8b"],
  "利空": ["rgba(62,207,142,0.15)", "#5fd9a4"],
  "中性": ["rgba(212,184,74,0.15)", "#d4b84a"],
};

const TYPE_STYLE: Record<string, [string, string]> = {
  policy:  ["rgba(255,200,100,0.15)", "#ffc864"],
  segment: ["rgba(120,180,255,0.15)", "#78b4ff"],
  company: ["rgba(180,180,180,0.12)", "#aaa"],
};

function Badge({
  children,
  bg = "rgba(180,180,180,0.12)",
  textColor = "var(--color-text-muted)",
}: {
  children: React.ReactNode;
  bg?: string;
  textColor?: string;
}) {
  return (
    <span style={{
      display: "inline-block", padding: "2px 8px", borderRadius: 4,
      fontSize: 11, background: bg, color: textColor,
      marginRight: 4, marginBottom: 4,
      border: `1px solid ${textColor}33`,
    }}>
      {children}
    </span>
  );
}

interface Props {
  selectedNode: GraphNode | null;
  selectedEdge: GraphEdge | null;
  nodes: GraphNode[];
  onExclude?: (code: string) => void;
  excluded?: string[];
}

export function DetailPanel({ selectedNode, selectedEdge, nodes, onExclude, excluded = [] }: Props) {
  const nodeMap = Object.fromEntries(nodes.map((n) => [n.id, n]));

  if (selectedEdge) {
    return (
      <div style={{ padding: 16 }}>
        <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
                      color: "var(--color-text-muted)", marginBottom: 12 }}>
          选中边
        </div>
        <div style={{ fontWeight: 500, marginBottom: 8, fontSize: 13 }}>
          {nodeMap[selectedEdge.from]?.label ?? selectedEdge.from}
          {" → "}
          {nodeMap[selectedEdge.to]?.label ?? selectedEdge.to}
        </div>
        <div style={{ marginBottom: 12 }}>
          {(() => {
            const [bg, tc] = DIR_STYLE[selectedEdge.direction] ?? ["rgba(180,180,180,0.15)", "#aaa"];
            return <Badge bg={bg} textColor={tc}>{selectedEdge.direction}</Badge>;
          })()}
          <Badge bg="rgba(200,200,100,0.12)" textColor="#d4b84a">{selectedEdge.magnitude}</Badge>
          <Badge bg="rgba(180,180,180,0.10)" textColor="#999">{selectedEdge.mechanism}</Badge>
        </div>
        <p style={{ fontSize: 12, color: "var(--color-text)", lineHeight: 1.7, margin: 0 }}>
          {selectedEdge.rationale}
        </p>
      </div>
    );
  }

  if (selectedNode) {
    const [bg, tc] = TYPE_STYLE[selectedNode.type] ?? TYPE_STYLE.company;
    const isExcluded = excluded.includes(selectedNode.id);
    return (
      <div style={{ padding: 16 }}>
        <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
                      color: "var(--color-text-muted)", marginBottom: 12 }}>
          选中节点
        </div>
        <div style={{ fontWeight: 500, fontSize: 15, marginBottom: 8 }}>{selectedNode.label}</div>
        <Badge bg={bg} textColor={tc}>{selectedNode.type}</Badge>
        {selectedNode.type === "company" && (
          <div style={{ fontSize: 12, color: "var(--color-text-muted)", marginTop: 10, lineHeight: 1.8 }}>
            {selectedNode.ticker && <div>股票代码：{selectedNode.ticker}</div>}
            {selectedNode.sw_l2 && <div>细分行业：{selectedNode.sw_l2}</div>}
            {selectedNode.market_cap != null && <div>总市值：{selectedNode.market_cap} 亿元</div>}
            {onExclude && (
              <button
                onClick={() => onExclude(selectedNode.id)}
                disabled={isExcluded}
                style={{
                  marginTop: 10, padding: "5px 12px", fontSize: 12, cursor: "pointer",
                  background: "rgba(255,91,92,0.12)", color: "#ff8a8b",
                  border: "1px solid rgba(255,91,92,0.35)", borderRadius: 4,
                  opacity: isExcluded ? 0.5 : 1,
                }}
              >
                {isExcluded ? "已标记移除" : "移除该企业"}
              </button>
            )}
          </div>
        )}
      </div>
    );
  }

  return (
    <div style={{ padding: 16, color: "var(--color-text-muted)", fontSize: 12 }}>
      点击图谱中的节点或边查看详情
    </div>
  );
}
