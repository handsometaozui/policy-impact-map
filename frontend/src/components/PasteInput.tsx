import { useState } from "react";

interface Props {
  onSubmit: (text: string) => void;
  loading?: boolean;
}

export function PasteInput({ onSubmit, loading }: Props) {
  const [text, setText] = useState("");
  const len = text.trim().length;
  const tooShort = len > 0 && len < 200;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <div style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
                    color: "var(--color-text-muted)" }}>
        粘贴新政策 · Analyze any policy
      </div>
      <textarea
        id="policy-text-input"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={"把政策文本粘贴到这里……\n建议 500 字以上，最多约 8000 字"}
        style={{
          minHeight: 160, padding: 12, resize: "vertical",
          background: "rgba(0,0,0,0.3)",
          border: `1px dashed ${tooShort ? "var(--color-bad)" : "rgba(255,255,255,0.3)"}`,
          borderRadius: 6, color: "var(--color-text)", fontSize: 13, fontFamily: "inherit",
        }}
      />
      {tooShort && (
        <div style={{ fontSize: 11, color: "var(--color-bad)" }}>
          政策文本不少于 200 字（当前 {len} 字）
        </div>
      )}
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <button
          disabled={len < 200 || loading}
          onClick={() => onSubmit(text.trim())}
          style={{
            padding: "9px 20px", cursor: len < 200 || loading ? "not-allowed" : "pointer",
            background: "var(--color-primary)",
            border: "1px solid rgba(120,180,255,0.6)",
            borderRadius: 6, color: "var(--color-text)", fontWeight: 500,
            opacity: len < 200 || loading ? 0.5 : 1,
          }}
        >
          {loading ? "分析中…" : "开始分析 →"}
        </button>
        <span style={{ fontSize: 11, color: "var(--color-text-muted)" }}>
          预计耗时 15–25 秒
        </span>
      </div>
    </div>
  );
}
