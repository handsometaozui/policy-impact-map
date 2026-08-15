import type { SSEPhase } from "../types";

interface Step { phase: SSEPhase; label: string; description: string; }

const STEPS: Step[] = [
  { phase: "parsing",   label: "解析政策要点",   description: "识别发文机关、生效期、政策工具…" },
  { phase: "chaining",  label: "推理产业链环节", description: "LLM 开放域推理上下游传导…" },
  { phase: "matching",  label: "检索候选公司",   description: "在本地 A 股公司库检索…" },
  { phase: "selecting", label: "挑选关联企业",   description: "LLM 从候选白名单中挑选…" },
  { phase: "report",    label: "生成分析报告",   description: "Jinja2 模板填充…" },
];

const ORDER: SSEPhase[] = ["parsing", "chaining", "matching", "selecting", "report", "complete"];

interface Props {
  currentPhase: SSEPhase;
  phaseDetails: Record<string, Record<string, unknown>>;
}

export function ProgressSteps({ currentPhase, phaseDetails }: Props) {
  const currentIdx = ORDER.indexOf(currentPhase);
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {STEPS.map((step) => {
        const idx = ORDER.indexOf(step.phase);
        const state = currentIdx > idx ? "done" : currentIdx === idx ? "active" : "todo";
        return (
          <div key={step.phase} style={{
            display: "flex", alignItems: "flex-start", gap: 12,
            opacity: state === "todo" ? 0.35 : 1,
          }}>
            <span style={{
              width: 22, height: 22, borderRadius: "50%", flexShrink: 0,
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 12,
              background: state === "done" ? "var(--color-primary-soft)" : "transparent",
              border: `1.5px solid ${state === "todo" ? "var(--color-border)" : "var(--color-primary)"}`,
              color: state === "done" ? "var(--color-text)" : "var(--color-text-muted)",
            }}>
              {state === "done" ? "✓" : ORDER.indexOf(step.phase) + 1}
            </span>
            <div>
              <div style={{ fontSize: 14, fontWeight: state === "active" ? 600 : 400 }}>
                {step.label}
              </div>
              <div style={{ fontSize: 12, color: "var(--color-text-muted)", marginTop: 2 }}>
                {describe(step.phase, phaseDetails) ?? step.description}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// 各阶段 done 后展示实时计数（Task 5 验证文案）
function describe(
  phase: SSEPhase, details: Record<string, Record<string, unknown>>
): string | null {
  const d = details[phase];
  if (!d) return null;
  switch (phase) {
    case "parsing":
      return d.title ? `已识别：${String(d.title)}` : null;
    case "chaining":
      return d.segments !== undefined
        ? `领域：${String(d.domain_tag ?? "—")} · ${String(d.segments)} 个环节`
        : null;
    case "matching":
      return d.candidates !== undefined ? `候选公司 ${String(d.candidates)} 家` : null;
    case "selecting":
      return d.companies !== undefined ? `选出 ${String(d.companies)} 家关联企业` : null;
    default:
      return null;
  }
}
