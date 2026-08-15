import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { Company } from "../types";

interface Props {
  onPick: (c: Company) => void;
  placeholder?: string;
}

export function CompanySearch({ onPick, placeholder = "搜索公司名称…" }: Props) {
  const [q, setQ] = useState("");
  const [items, setItems] = useState<Company[]>([]);
  const [open, setOpen] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => {
    window.clearTimeout(timer.current);
    if (q.trim().length < 2) {
      setItems([]);
      setOpen(false);
      return;
    }
    timer.current = window.setTimeout(async () => {
      try {
        const resp = await api.searchCompanies(q.trim());
        setItems(resp.items);
        setOpen(true);
      } catch {
        setItems([]);
        setOpen(false);
      }
    }, 300);
    return () => window.clearTimeout(timer.current);
  }, [q]);

  return (
    <div style={{ position: "relative" }}>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={placeholder}
        style={{
          width: "100%", boxSizing: "border-box", padding: "6px 10px",
          background: "var(--color-surface-2)", color: "var(--color-text)",
          border: "1px solid var(--color-border)", borderRadius: 4, fontSize: 12,
        }}
      />
      {open && items.length > 0 && (
        <div style={{
          position: "absolute", top: "100%", left: 0, right: 0, zIndex: 10,
          background: "var(--color-surface)", border: "1px solid var(--color-border)",
          borderRadius: 4, marginTop: 2, maxHeight: 200, overflow: "auto",
          boxShadow: "0 4px 12px rgba(0,0,0,0.4)",
        }}>
          {items.map((c) => (
            <div
              key={c.code}
              onClick={() => { onPick(c); setQ(""); setOpen(false); }}
              style={{ padding: "6px 10px", cursor: "pointer", fontSize: 12 }}
              onMouseEnter={(e) => (e.currentTarget.style.background = "rgba(255,255,255,0.06)")}
              onMouseLeave={(e) => (e.currentTarget.style.background = "transparent")}
            >
              <span>{c.name}</span>
              <span style={{ color: "var(--color-text-muted)", marginLeft: 8, fontSize: 11 }}>
                {c.code} · {c.sw_l2 || c.sw_l1 || "未分类"}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
