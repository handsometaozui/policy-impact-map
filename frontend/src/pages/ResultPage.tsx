import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { CompanySearch } from "../components/CompanySearch";
import { DetailPanel } from "../components/DetailPanel";
import { GraphCanvas } from "../components/GraphCanvas";
import { ReportView } from "../components/ReportView";
import type { AnalysisResult, Company, GraphEdge, GraphNode } from "../types";

type Tab = "graph" | "report" | "json";

const btnStyle: React.CSSProperties = {
  padding: "6px 14px", cursor: "pointer",
  background: "rgba(255,255,255,0.06)",
  border: "1px solid var(--color-border)",
  borderRadius: 4, color: "var(--color-text)", fontSize: 12,
};

export function ResultPage() {
  const { policyId = "" } = useParams();
  const navigate = useNavigate();
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [tab, setTab] = useState<Tab>("graph");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);
  const [exporting, setExporting] = useState(false);
  const [excluded, setExcluded] = useState<string[]>([]);
  const [includeCompany, setIncludeCompany] = useState<Company | null>(null);
  const [refining, setRefining] = useState(false);
  const [refineError, setRefineError] = useState("");
  // refine 后被移除的节点已不在新图里，label 查不到，用移除时的快照兜底
  const excludedLabelsRef = useRef(new Map<string, string>());

  useEffect(() => {
    setResult(null);
    setExcluded([]);
    excludedLabelsRef.current.clear();
    setIncludeCompany(null);
    setRefineError("");
    api.getPolicy(policyId).then(setResult).catch(console.error);
  }, [policyId]);

  const handleExport = async () => {
    setExporting(true);
    try { await api.exportDocx(policyId); }
    catch { alert("导出失败，请重试"); }
    finally { setExporting(false); }
  };

  // 引用必须稳定：GraphCanvas 的 useEffect 依赖这两个回调，内联箭头会导致每次点击后图被销毁重建、高亮丢失
  const handleSelectNode = useCallback((n: GraphNode) => {
    setSelectedNode(n);
    setSelectedEdge(null);
  }, []);
  const handleSelectEdge = useCallback((e: GraphEdge) => {
    setSelectedEdge(e);
    setSelectedNode(null);
  }, []);

  const handleExclude = (code: string) => {
    const label = result?.graph.nodes.find((n) => n.id === code)?.label;
    if (label) excludedLabelsRef.current.set(code, label);
    setExcluded((prev) => (prev.includes(code) ? prev : [...prev, code]));
  };

  const dirty = excluded.length > 0 || includeCompany !== null;

  const handleRefine = async () => {
    if (!result || !dirty) return;
    setRefining(true);
    setRefineError("");
    try {
      const resp = await api.refine(policyId, {
        // include_hint 只发公司名——后端按 name/code LIKE 查库，带括号代码会匹配失败
        exclude: excluded,
        include_hint: includeCompany?.name ?? null,
      });
      setResult({ ...result, graph: resp.graph, report: resp.report });
      setSelectedNode(null);
      setSelectedEdge(null);
      setIncludeCompany(null);
    } catch (e) {
      setRefineError(e instanceof Error ? e.message : "重推理失败，请重试");
    } finally {
      setRefining(false);
    }
  };

  if (!result) {
    return (
      <div style={{ textAlign: "center", padding: 80, color: "var(--color-text-muted)" }}>
        加载中…
      </div>
    );
  }

  const tabs: { key: Tab; label: string }[] = [
    { key: "graph", label: "图谱视图" },
    { key: "report", label: "报告视图" },
    { key: "json", label: "要点 JSON" },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh" }}>
      {/* Top bar */}
      <div style={{
        display: "flex", alignItems: "center", justifyContent: "space-between",
        padding: "12px 24px",
        background: "var(--color-surface)",
        borderBottom: "1px solid var(--color-border)",
        flexShrink: 0,
      }}>
        <div style={{ fontWeight: 600, fontSize: 15, flex: 1, marginRight: 16 }}>
          {result.elements.title}
          {result.domain_tag && (
            <span style={{
              marginLeft: 10, padding: "2px 8px", borderRadius: 4, fontSize: 11,
              background: "var(--color-primary-soft)", color: "var(--color-text)",
            }}>
              {result.domain_tag}
            </span>
          )}
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => navigate("/policies")} style={btnStyle}>← 返回政策库</button>
          <button onClick={handleExport} disabled={exporting} style={btnStyle}>
            {exporting ? "导出中…" : "导出 Word"}
          </button>
        </div>
      </div>

      {/* Tab bar */}
      <div style={{
        display: "flex", gap: 4, padding: "8px 24px 0",
        background: "rgba(255,255,255,0.02)",
        borderBottom: "1px solid var(--color-border)", flexShrink: 0,
      }}>
        {tabs.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)} style={{
            padding: "6px 16px", borderRadius: "4px 4px 0 0",
            background: tab === t.key ? "rgba(0,0,0,0.35)" : "transparent",
            border: "none",
            color: tab === t.key ? "var(--color-text)" : "var(--color-text-muted)",
            cursor: "pointer", fontSize: 13,
          }}>
            {t.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div style={{ flex: 1, display: "flex", overflow: "hidden" }}>
        {tab === "graph" && (
          <>
            <div style={{ flex: 1.8, position: "relative", overflow: "hidden", minHeight: 0 }}>
              <GraphCanvas
                graph={result.graph}
                onSelectNode={handleSelectNode}
                onSelectEdge={handleSelectEdge}
              />
              {result.graph.warnings.length > 0 && (
                <div style={{
                  position: "absolute", top: 12, left: 12,
                  padding: "6px 10px",
                  background: "rgba(255,200,100,0.1)", borderRadius: 4,
                  fontSize: 11, color: "var(--color-policy)",
                }}>
                  ⚠ {result.graph.warnings.join("；")}
                </div>
              )}
              {refining && (
                <div style={{
                  position: "absolute", inset: 0, display: "flex",
                  alignItems: "center", justifyContent: "center",
                  background: "rgba(0,0,0,0.45)", fontSize: 13, zIndex: 5,
                }}>
                  正在基于调整重新推理…（约 20-40 秒）
                </div>
              )}
            </div>
            <div style={{
              width: 280, borderLeft: "1px solid var(--color-border)",
              display: "flex", flexDirection: "column", flexShrink: 0,
            }}>
              <div style={{ flex: 1, overflow: "auto" }}>
                <DetailPanel
                  selectedNode={selectedNode}
                  selectedEdge={selectedEdge}
                  nodes={result.graph.nodes}
                  onExclude={handleExclude}
                  excluded={excluded}
                />
              </div>
              {/* 调整区 */}
              <div style={{
                borderTop: "1px solid var(--color-border)", padding: 12,
                flexShrink: 0, background: "var(--color-surface)",
              }}>
                <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
                              color: "var(--color-text-muted)", marginBottom: 8 }}>
                  调整企业
                </div>
                {excluded.length > 0 && (
                  <div style={{ marginBottom: 8 }}>
                    {excluded.map((code) => {
                      const label = result.graph.nodes.find((n) => n.id === code)?.label
                        ?? excludedLabelsRef.current.get(code) ?? code;
                      return (
                        <span key={code} style={{
                          display: "inline-flex", alignItems: "center", gap: 4,
                          padding: "2px 8px", borderRadius: 4, fontSize: 11,
                          background: "rgba(255,91,92,0.12)", color: "#ff8a8b",
                          marginRight: 4, marginBottom: 4,
                        }}>
                          移除 {label}
                          <span
                            onClick={() => setExcluded((prev) => prev.filter((c) => c !== code))}
                            style={{ cursor: "pointer", fontWeight: 700 }}
                          >
                            ×
                          </span>
                        </span>
                      );
                    })}
                  </div>
                )}
                <CompanySearch onPick={setIncludeCompany} placeholder="添加企业（输入名称搜索）…" />
                {includeCompany && (
                  <div style={{ marginTop: 6, fontSize: 11, color: "#5fd9a4" }}>
                    添加意向：{includeCompany.name}（{includeCompany.code}）
                    <span
                      onClick={() => setIncludeCompany(null)}
                      style={{ cursor: "pointer", marginLeft: 6, fontWeight: 700 }}
                    >
                      ×
                    </span>
                  </div>
                )}
                {refineError && (
                  <div style={{ marginTop: 6, fontSize: 11, color: "var(--color-bad)" }}>
                    {refineError}
                  </div>
                )}
                <button
                  onClick={handleRefine}
                  disabled={!dirty || refining}
                  style={{
                    ...btnStyle, width: "100%", marginTop: 10,
                    background: dirty ? "var(--color-primary)" : "rgba(255,255,255,0.06)",
                    opacity: !dirty || refining ? 0.5 : 1,
                    cursor: !dirty || refining ? "not-allowed" : "pointer",
                  }}
                >
                  {refining ? "重新推理中…" : "基于调整重新推理"}
                </button>
              </div>
            </div>
          </>
        )}
        {tab === "report" && (
          <div style={{ flex: 1, padding: 32, overflow: "auto", maxWidth: 800 }}>
            <ReportView markdown={result.report} />
          </div>
        )}
        {tab === "json" && (
          <pre style={{
            flex: 1, padding: 24, overflow: "auto",
            fontSize: 11, color: "var(--color-text-muted)", margin: 0,
          }}>
            {JSON.stringify(result.elements, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}
