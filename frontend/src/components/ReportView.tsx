import type { ReactNode } from "react";

interface Props { markdown: string; }

/** Parse inline markdown: **bold**, *italic*, `code` */
function parseInline(text: string): ReactNode[] {
  // token regex: **bold** | *italic* | `code`
  const pattern = /(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)/g;
  const result: ReactNode[] = [];
  let last = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) {
      result.push(text.slice(last, match.index));
    }
    if (match[2] !== undefined) {
      result.push(<strong key={match.index} style={{ color: "#e8e8e8", fontWeight: 600 }}>{match[2]}</strong>);
    } else if (match[3] !== undefined) {
      result.push(<em key={match.index}>{match[3]}</em>);
    } else if (match[4] !== undefined) {
      result.push(
        <code key={match.index} style={{
          background: "rgba(255,255,255,0.08)", borderRadius: 3,
          padding: "1px 5px", fontSize: "0.92em", fontFamily: "monospace",
        }}>
          {match[4]}
        </code>
      );
    }
    last = match.index + match[0].length;
  }
  if (last < text.length) result.push(text.slice(last));
  return result;
}

export function ReportView({ markdown }: Props) {
  const lines = markdown.split("\n");

  return (
    <div style={{ lineHeight: 1.85, fontSize: 13, color: "var(--color-text)" }}>
      {lines.map((line, i) => {
        if (line.startsWith("# "))
          return (
            <h1 key={i} style={{ color: "var(--color-policy)", fontSize: 20, margin: "0 0 16px", fontWeight: 700 }}>
              {parseInline(line.slice(2))}
            </h1>
          );
        if (line.startsWith("## "))
          return (
            <h2 key={i} style={{ color: "var(--color-industry)", fontSize: 16, margin: "28px 0 10px", fontWeight: 600 }}>
              {parseInline(line.slice(3))}
            </h2>
          );
        if (line.startsWith("### "))
          return (
            <h3 key={i} style={{ color: "var(--color-text)", fontSize: 14, margin: "18px 0 6px", fontWeight: 600 }}>
              {parseInline(line.slice(4))}
            </h3>
          );
        if (line.startsWith("- ") || line.startsWith("• "))
          return (
            <div key={i} style={{ display: "flex", gap: 8, margin: "5px 0 5px 8px" }}>
              <span style={{ color: "var(--color-industry)", flexShrink: 0, marginTop: 1 }}>•</span>
              <span>{parseInline(line.slice(2))}</span>
            </div>
          );
        if (!line.trim())
          return <div key={i} style={{ height: 8 }} />;
        return (
          <p key={i} style={{ margin: "5px 0" }}>
            {parseInline(line)}
          </p>
        );
      })}
    </div>
  );
}
