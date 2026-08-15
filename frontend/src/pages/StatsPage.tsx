import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Stats } from "../types";

const CARDS: { key: keyof Stats; label: string; unit: string }[] = [
  { key: "companies", label: "公司库", unit: "家" },
  { key: "policies", label: "政策库", unit: "条" },
  { key: "analyzed", label: "已分析", unit: "条" },
];

export function StatsPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getStats().then(setStats).catch((e) => setError(e instanceof Error ? e.message : String(e)));
  }, []);

  return (
    <div style={{ padding: 32 }}>
      <h2 style={{ fontSize: 18, marginBottom: 24 }}>数据概览</h2>
      {error && <div style={{ color: "var(--color-bad)", fontSize: 13 }}>{error}</div>}
      <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
        {CARDS.map((c) => (
          <div key={c.key} style={{
            width: 200, padding: "24px 20px",
            background: "var(--color-surface)",
            border: "1px solid var(--color-border)", borderRadius: 8,
          }}>
            <div style={{ fontSize: 12, color: "var(--color-text-muted)", marginBottom: 8 }}>
              {c.label}
            </div>
            <div style={{ fontSize: 32, fontWeight: 600 }}>
              {stats ? stats[c.key].toLocaleString() : "—"}
              <span style={{ fontSize: 13, fontWeight: 400, color: "var(--color-text-muted)", marginLeft: 6 }}>
                {c.unit}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
