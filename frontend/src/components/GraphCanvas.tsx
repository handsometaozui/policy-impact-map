import { Graph } from "@antv/g6";
import { useEffect, useRef, useState } from "react";
import type { GraphEdge, GraphNode, ImpactGraph } from "../types";

interface Props {
  graph: ImpactGraph;
  onSelectNode: (n: GraphNode) => void;
  onSelectEdge: (e: GraphEdge) => void;
}

// A 股习惯：利好红、利空绿
const DIR_COLOR: Record<string, string> = {
  "利好": "#ff5b5c",
  "利空": "#3ecf8e",
  "中性": "#d4b84a",
};

const NODE_FILL: Record<string, string> = {
  policy:  "rgba(255,200,100,0.28)",
  segment: "rgba(100,160,255,0.28)",
  company: "rgba(180,180,180,0.20)",
};

const NODE_STROKE: Record<string, string> = {
  policy:  "#ffc864",
  segment: "#78b4ff",
  company: "rgba(200,200,200,0.55)",
};

interface Tooltip {
  x: number;
  y: number;
  node: GraphNode;
}

export function GraphCanvas({ graph, onSelectNode, onSelectEdge }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const graphRef = useRef<Graph | null>(null);
  const [tooltip, setTooltip] = useState<Tooltip | null>(null);

  useEffect(() => {
    setTooltip(null);
    const container = containerRef.current;
    if (!container) return;

    const old = graphRef.current;
    graphRef.current = null;
    if (old) { try { old.destroy(); } catch { /* ignore */ } }

    const width = container.clientWidth || 800;
    const height = container.clientHeight || 500;

    const nodeIdSet = new Set(graph.nodes.map((n) => n.id));
    const labelToId = new Map(graph.nodes.map((n) => [n.label, n.id]));
    const resolveId = (ref: string | undefined): string | null => {
      if (!ref) return null;
      if (nodeIdSet.has(ref)) return ref;
      return labelToId.get(ref) ?? null;
    };

    const nodes = graph.nodes.map((n) => ({
      id: n.id,
      data: { label: n.label, type: n.type, _raw: n },
    }));

    const edges = graph.edges
      .map((e, i) => {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const raw = e as any;
        const src = resolveId(raw.from ?? raw.from_id);
        const tgt = resolveId(raw.to ?? raw.to_id);
        if (!src || !tgt) return null;
        return {
          id: `edge-${i}`,
          source: src,
          target: tgt,
          data: {
            label: `${e.direction} · ${e.magnitude}`,
            direction: e.direction,
            _raw: e,
          },
        };
      })
      .filter(Boolean) as {
        id: string; source: string; target: string;
        data: Record<string, unknown>;
      }[];

    // segment 高亮用：邻接表
    const adjacency = new Map<string, { edgeIds: string[]; nodeIds: string[] }>();
    for (const n of graph.nodes) adjacency.set(n.id, { edgeIds: [], nodeIds: [n.id] });
    edges.forEach((e) => {
      adjacency.get(e.source)?.edgeIds.push(e.id);
      adjacency.get(e.source)?.nodeIds.push(e.target);
      adjacency.get(e.target)?.edgeIds.push(e.id);
      adjacency.get(e.target)?.nodeIds.push(e.source);
    });

    const g = new Graph({
      container,
      width,
      height,
      autoFit: "view",
      // 底部留白多一些，避免深链末端节点压住图例/贴边
      padding: [24, 24, 56, 24],
      data: { nodes, edges },
      node: {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        style: (d: any) => {
          const rawNode = d?.data?._raw as GraphNode | undefined;
          const t = (d?.data?.type as string | undefined) ?? "company";
          const label = (d?.data?.label as string | undefined) ?? "";
          const size = t === "policy" ? 90 : t === "segment" ? 72 : 56;
          const text = t === "company" && rawNode?.ticker
            ? `${label}\n${rawNode.ticker}`
            : label;
          return {
            fill: NODE_FILL[t] ?? NODE_FILL.company,
            stroke: NODE_STROKE[t] ?? NODE_STROKE.company,
            lineWidth: 1.5,
            radius: 8,
            size,
            labelText: text,
            labelFill: "#e8e8e8",
            labelFontSize: t === "company" ? 10 : 12,
            labelFontWeight: 500,
            labelPlacement: "center",
            labelWordWrap: true,
            labelMaxWidth: t === "company" ? size + 14 : size - 6,
            labelMaxLines: 2,
          };
        },
        state: {
          inactive: { opacity: 0.15, labelOpacity: 0.15 },
          // G6 5.1 移除状态后不会重绘回基础样式，必须用显式 normal 状态恢复
          normal: { opacity: 1, labelOpacity: 1 },
        },
      },
      edge: {
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        style: (d: any) => ({
          stroke: DIR_COLOR[(d?.data?.direction as string | undefined) ?? ""] ?? "#888",
          lineWidth: 1.5,
          endArrow: true,
          endArrowSize: 8,
          labelText: (d?.data?.label as string | undefined) ?? "",
          labelFill: "#bbb",
          labelFontSize: 10,
          labelBackground: true,
          labelBackgroundFill: "rgba(0,0,0,0.55)",
          labelBackgroundRadius: 3,
        }),
        state: {
          inactive: { opacity: 0.1, labelOpacity: 0 },
          normal: { opacity: 1, labelOpacity: 1 },
        },
      },
      layout: {
        type: "dagre",
        rankdir: "TB",
        nodesep: 50,
        ranksep: 90,
      },
      // click-select 会用点击前的状态快照异步覆写 setElementState，与传导高亮竞态——不要加回来
      behaviors: ["drag-canvas", "zoom-canvas", "drag-element"],
      background: "transparent",
    });

    graphRef.current = g;

    const clearHighlight = () => {
      const states: Record<string, string[]> = {};
      nodes.forEach((n) => { states[n.id] = ["normal"]; });
      edges.forEach((e) => { states[e.id] = ["normal"]; });
      g.setElementState(states).catch(() => { /* destroyed */ });
    };

    const highlightSegment = (segId: string) => {
      const adj = adjacency.get(segId);
      if (!adj) return;
      const keepNodes = new Set(adj.nodeIds);
      const keepEdges = new Set(adj.edgeIds);
      const states: Record<string, string[]> = {};
      nodes.forEach((n) => { states[n.id] = keepNodes.has(n.id) ? ["normal"] : ["inactive"]; });
      edges.forEach((e) => { states[e.id] = keepEdges.has(e.id) ? ["normal"] : ["inactive"]; });
      g.setElementState(states).catch(() => { /* destroyed */ });
    };

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    g.on("node:click", (evt: any) => {
      const raw = graph.nodes.find((n) => n.id === evt.target?.id);
      if (!raw) return;
      onSelectNode(raw);
      if (raw.type === "segment") highlightSegment(raw.id);
      else clearHighlight();
    });

    g.on("canvas:click", () => clearHighlight());

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    g.on("edge:click", (evt: any) => {
      const edgeId: string | undefined = evt.target?.id;
      if (!edgeId) return;
      const idx = parseInt(edgeId.replace("edge-", ""), 10);
      const raw = graph.edges[idx];
      if (raw) onSelectEdge(raw);
    });

    // hover tooltip（仅公司节点）
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    g.on("node:pointerenter", (evt: any) => {
      const raw = graph.nodes.find((n) => n.id === evt.target?.id);
      if (!raw || raw.type !== "company") return;
      const client = evt?.client ?? { x: 0, y: 0 };
      const rect = container.getBoundingClientRect();
      setTooltip({ x: client.x - rect.left + 12, y: client.y - rect.top + 12, node: raw });
    });
    g.on("node:pointerleave", () => setTooltip(null));

    // autoFit 只在初次布局生效，深链（5+ 层）标签渲染后会超出画布，需再 fit 一次
    g.render()
      .then(() => { if (graphRef.current === g) return g.fitView({ direction: "both" }); })
      .catch(() => { /* destroyed before completion */ });

    const handleResize = () => {
      if (graphRef.current === g) {
        try { g.setSize(container.clientWidth, container.clientHeight); } catch { /* ignore */ }
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      if (graphRef.current === g) graphRef.current = null;
      try { g.destroy(); } catch { /* ignore */ }
    };
  }, [graph, onSelectNode, onSelectEdge]);

  return (
    <div style={{ position: "relative", width: "100%", height: "100%" }}>
      <div ref={containerRef} style={{ width: "100%", height: "100%" }} />

      {tooltip && (
        <div style={{
          position: "absolute", left: tooltip.x, top: tooltip.y,
          padding: "8px 12px", borderRadius: 6, pointerEvents: "none",
          background: "var(--color-surface-2)", border: "1px solid var(--color-border)",
          fontSize: 11, color: "var(--color-text)", zIndex: 10, maxWidth: 220,
        }}>
          <div style={{ fontWeight: 600, marginBottom: 4 }}>
            {tooltip.node.label}
            {tooltip.node.ticker && (
              <span style={{ color: "var(--color-text-muted)", marginLeft: 6 }}>
                {tooltip.node.ticker}
              </span>
            )}
          </div>
          {tooltip.node.sw_l2 && <div>行业：{tooltip.node.sw_l2}</div>}
          {tooltip.node.market_cap !== undefined && tooltip.node.market_cap > 0 && (
            <div>总市值：{tooltip.node.market_cap} 亿元</div>
          )}
        </div>
      )}

      {/* 图例：A 股配色 */}
      <div style={{
        position: "absolute", bottom: 12, left: 12,
        display: "flex", gap: 14, fontSize: 11,
        color: "var(--color-text-muted)", pointerEvents: "none",
        background: "rgba(0,0,0,0.4)", padding: "4px 10px", borderRadius: 6,
      }}>
        {([
          ["利好", "#ff5b5c"],
          ["利空", "#3ecf8e"],
          ["中性", "#d4b84a"],
        ] as [string, string][]).map(([label, color]) => (
          <span key={label} style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <span style={{
              width: 22, height: 2, background: color,
              display: "inline-block", borderRadius: 1,
            }} />
            {label}
          </span>
        ))}
        <span style={{ marginLeft: 4, opacity: 0.6 }}>· 点击环节高亮传导路径</span>
      </div>
    </div>
  );
}
