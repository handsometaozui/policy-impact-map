import type { PolicyItem } from "../types";

const SOURCE_LABEL: Record<string, string> = {
  gov_cn: "国务院",
  ndrc: "发改委",
  mee: "生态环境部",
};

interface Props {
  policies: PolicyItem[];
  activeId: string | null;
  loading: boolean;
  onSelect: (p: PolicyItem) => void;
}

export function PolicyList({ policies, activeId, loading, onSelect }: Props) {
  if (policies.length === 0) {
    return (
      <div style={{
        padding: "24px 12px", textAlign: "center",
        color: "var(--color-text-muted)", fontSize: 12,
        border: "1px dashed var(--color-border)", borderRadius: 6,
      }}>
        暂无匹配政策 — 调整筛选条件或点击「手动抓取」
      </div>
    );
  }
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {policies.map((p) => {
        const isActive = activeId === p.id;
        const isAnalyzed = p.status === "analyzed";
        return (
          <button
            key={p.id}
            onClick={() => !loading && onSelect(p)}
            disabled={loading}
            style={{
              textAlign: "left", padding: "10px 12px",
              cursor: loading ? "wait" : "pointer",
              background: isActive ? "var(--color-primary-soft)" : "var(--color-surface)",
              border: `1px solid ${isActive ? "var(--color-primary)" : "var(--color-border)"}`,
              borderRadius: 6, color: "var(--color-text)", opacity: loading ? 0.6 : 1,
              transition: "background 0.15s",
            }}
          >
            <div style={{ fontWeight: 500, fontSize: 13, marginBottom: 4 }}>{p.title}</div>
            <div style={{
              fontSize: 11, color: "var(--color-text-muted)",
              display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap",
            }}>
              <span style={{
                padding: "1px 6px", borderRadius: 3, fontSize: 10,
                background: "var(--color-primary-soft)", color: "var(--color-segment)",
              }}>
                {SOURCE_LABEL[p.source] ?? p.source}
              </span>
              <span>{p.issuer}</span>
              {p.date && <span>· {p.date}</span>}
              {p.domain_tag && (
                <span style={{
                  padding: "1px 6px", borderRadius: 3, fontSize: 10,
                  background: "rgba(255,200,100,0.12)", color: "var(--color-policy)",
                }}>
                  {p.domain_tag}
                </span>
              )}
              <span style={{
                marginLeft: "auto",
                padding: "1px 6px", borderRadius: 3, fontSize: 10,
                background: isAnalyzed ? "rgba(62,207,142,0.12)" : "rgba(250,173,20,0.12)",
                color: isAnalyzed ? "var(--color-bearish)" : "#ffc53d",
                border: `1px solid ${isAnalyzed ? "rgba(62,207,142,0.3)" : "rgba(250,173,20,0.25)"}`,
              }}>
                {isAnalyzed ? "已分析" : "点击分析"}
              </span>
            </div>
          </button>
        );
      })}
    </div>
  );
}
