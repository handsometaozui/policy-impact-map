import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { ProgressSteps } from "../components/ProgressSteps";
import type { SSEEvent, SSEPhase } from "../types";

export function AnalyzingPage() {
  const { taskId = "" } = useParams();
  const navigate = useNavigate();
  const [phase, setPhase] = useState<SSEPhase>("parsing");
  const [phaseDetails, setPhaseDetails] = useState<Record<string, Record<string, unknown>>>({});
  const closerRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!taskId) return;
    closerRef.current = api.streamAnalyze(
      taskId,
      (evt: SSEEvent) => {
        setPhase(evt.phase);
        setPhaseDetails((prev) => ({ ...prev, [evt.phase]: evt.detail }));
        if (evt.phase === "complete") {
          navigate(`/result/${String(evt.detail.policy_id ?? taskId)}`);
        }
        if (evt.phase === "error") {
          navigate("/policies", {
            state: { error: String(evt.detail.message ?? "分析失败，请重试") },
          });
        }
      },
      (err) => navigate("/policies", { state: { error: err.message } })
    );
    return () => closerRef.current?.();
  }, [taskId, navigate]);

  return (
    <div style={{ maxWidth: 640, margin: "0 auto", padding: "60px 24px" }}>
      <h2 style={{ color: "var(--color-policy)", marginBottom: 8 }}>正在分析</h2>
      <p style={{ color: "var(--color-text-muted)", fontSize: 13, marginBottom: 32 }}>
        SSE 流式进度 — 请稍候…
      </p>
      <ProgressSteps currentPhase={phase} phaseDetails={phaseDetails} />
    </div>
  );
}
