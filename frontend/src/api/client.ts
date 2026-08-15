import type {
  AnalysisResult, Company, PolicyListParams, PolicyListResponse,
  RefineResponse, SSEEvent, Stats,
} from "../types";

const BASE = (import.meta as unknown as { env: Record<string, string> }).env?.VITE_API_BASE ?? "";

async function get<T>(path: string): Promise<T> {
  const resp = await fetch(`${BASE}${path}`);
  if (!resp.ok) throw new Error(`GET ${path} → ${resp.status}`);
  return resp.json() as Promise<T>;
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(
      err?.detail?.error?.message ?? `POST ${path} → ${resp.status}`
    );
  }
  return resp.json() as Promise<T>;
}

export const api = {
  listPolicies: (params: PolicyListParams = {}) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    }
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return get<PolicyListResponse>(`/api/policies${suffix}`);
  },

  getPolicy: (id: string) => get<AnalysisResult>(`/api/policies/${id}`),

  startAnalyze: (text: string, policyId?: string) =>
    post<{ task_id: string }>("/api/analyze", { text, policy_id: policyId }),

  refine: (taskId: string, body: { exclude: string[]; include_hint?: string | null }) =>
    post<RefineResponse>(`/api/analyze/${taskId}/refine`, body),

  searchCompanies: (q: string) =>
    get<{ items: Company[] }>(`/api/companies/search?q=${encodeURIComponent(q)}`),

  getStats: () => get<Stats>("/api/stats"),

  triggerCrawl: () => post<{ started: boolean }>("/api/crawl"),

  streamAnalyze(
    taskId: string,
    onEvent: (evt: SSEEvent) => void,
    onError: (err: Error) => void
  ): () => void {
    // 政策文本已在 POST /api/analyze 时存服务器端，stream 只需 taskId
    const url = `${BASE}/api/analyze/${taskId}/stream`;
    const es = new EventSource(url);
    let completed = false;
    es.onmessage = (e) => {
      try {
        const evt = JSON.parse(e.data as string) as SSEEvent;
        if (evt.phase === "complete") {
          completed = true;
          es.close();
        }
        onEvent(evt);
      } catch {
        // ignore parse errors
      }
    };
    es.onerror = () => {
      if (completed) return; // 正常结束，忽略
      onError(new Error("SSE 连接中断"));
      es.close();
    };
    return () => es.close();
  },

  exportDocx: async (policyId: string): Promise<void> => {
    const resp = await fetch(`${BASE}/api/export/${policyId}/docx`, { method: "POST" });
    if (!resp.ok) throw new Error(`导出失败: ${resp.status}`);
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${policyId}_analysis.docx`;
    a.click();
    URL.revokeObjectURL(url);
  },
};
