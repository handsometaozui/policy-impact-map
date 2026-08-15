import { PasteInput } from "./PasteInput";

interface Props {
  open: boolean;
  loading: boolean;
  onClose: () => void;
  onSubmit: (text: string) => void;
}

export function PasteModal({ open, loading, onClose, onSubmit }: Props) {
  if (!open) return null;
  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed", inset: 0, zIndex: 100,
        background: "rgba(0,0,0,0.6)",
        display: "flex", alignItems: "center", justifyContent: "center",
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        style={{
          width: 560, maxWidth: "90vw", padding: 24,
          background: "var(--color-surface-2)",
          border: "1px solid var(--color-border)", borderRadius: 10,
        }}
      >
        <div style={{
          display: "flex", justifyContent: "space-between",
          alignItems: "center", marginBottom: 16,
        }}>
          <span style={{ fontWeight: 600, fontSize: 14 }}>粘贴政策文本分析</span>
          <button onClick={onClose} style={{
            background: "none", border: "none", cursor: "pointer",
            color: "var(--color-text-muted)", fontSize: 16,
          }}>
            ×
          </button>
        </div>
        <PasteInput onSubmit={onSubmit} loading={loading} />
      </div>
    </div>
  );
}
