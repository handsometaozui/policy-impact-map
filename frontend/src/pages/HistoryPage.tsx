import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { PolicyItem } from "../types";

export function HistoryPage() {
  const [items, setItems] = useState<PolicyItem[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    api.listPolicies({ page_size: 50 })
      .then((r) => setItems(r.items.filter((p) => p.status === "analyzed")))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div style={{ padding: 32, maxWidth: 800 }}>
      <h2 style={{ fontSize: 18, marginBottom: 24 }}>分析历史</h2>
      {loading && <div style={{ color: "var(--color-text-muted)", fontSize: 13 }}>加载中…</div>}
      {!loading && items.length === 0 && (
        <div style={{ color: "var(--color-text-muted)", fontSize: 13 }}>
          暂无已分析的政策，去政策库选一条开始分析吧。
        </div>
      )}
      {items.map((p) => (
        <div
          key={p.id}
          onClick={() => navigate(`/result/${p.id}`)}
          style={{
            padding: "12px 16px", marginBottom: 8, cursor: "pointer",
            background: "var(--color-surface)",
            border: "1px solid var(--color-border)", borderRadius: 6,
          }}
          onMouseEnter={(e) => (e.currentTarget.style.borderColor = "var(--color-primary)")}
          onMouseLeave={(e) => (e.currentTarget.style.borderColor = "var(--color-border)")}
        >
          <div style={{ fontSize: 13, fontWeight: 500, marginBottom: 4 }}>{p.title}</div>
          <div style={{ fontSize: 11, color: "var(--color-text-muted)" }}>
            {p.date}
            {p.domain_tag && (
              <span style={{
                marginLeft: 8, padding: "1px 6px", borderRadius: 3,
                background: "var(--color-primary-soft)",
              }}>
                {p.domain_tag}
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
