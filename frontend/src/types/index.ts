export type Direction = "利好" | "利空" | "中性";
export type Magnitude = "强" | "中" | "弱";
export type Mechanism =
  | "需求拉动" | "订单传导" | "原料需求" | "成本传导"
  | "竞争替代" | "供给约束" | "合规成本" | "其他";
export type NodeType = "policy" | "segment" | "company";
export type SSEPhase =
  | "parsing" | "chaining" | "matching" | "selecting"
  | "report" | "complete" | "error";

export interface GraphNode {
  id: string;
  type: NodeType;
  label: string;
  tier: number;
  ticker?: string;
  sw_l2?: string;
  market_cap?: number;   // 亿元
}

export interface GraphEdge {
  from: string;
  to: string;
  direction: Direction;
  magnitude: Magnitude;
  mechanism: Mechanism;
  rationale: string;
}

export interface ImpactGraph {
  policy_id: string;
  generated_at: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  warnings: string[];
}

export interface KeyClause {
  period: string;
  action: string;
}

export interface PolicyElements {
  policy_id: string;
  title: string;
  issuers: string[];
  publish_date: string | null;
  effective_date: string | null;
  expiry_date: string | null;
  policy_type: string | null;
  policy_instruments: string[];
  target_objects: string[];
  key_clauses: KeyClause[];
  summary: string;
  parse_confidence: number;
}

export interface PolicyItem {
  id: string;
  title: string;
  issuer: string;
  date: string;
  url?: string;
  source: string;        // gov_cn / ndrc / mee
  domain_tag: string;    // LLM 回填的领域标签，未分析时为 ""
  status: "analyzed" | "pending";
}

export interface PolicyListResponse {
  items: PolicyItem[];
  total: number;
}

export interface PolicyListParams {
  q?: string;
  source?: string;
  domain_tag?: string;
  date_from?: string;
  date_to?: string;
  page?: number;
  page_size?: number;
}

export interface Company {
  code: string;
  name: string;
  sw_l1: string;
  sw_l2: string;
  market_cap: number;    // 亿元
}

export interface Stats {
  companies: number;
  policies: number;
  analyzed: number;
}

export interface AnalysisResult {
  elements: PolicyElements;
  graph: ImpactGraph;
  report: string;
  chain?: unknown;
  candidates?: Record<string, Company[]>;
  domain_tag?: string;
}

export interface RefineResponse {
  graph: ImpactGraph;
  report: string;
}

export interface SSEEvent {
  phase: SSEPhase;
  status: "active" | "done" | "error";
  progress: number;
  detail: Record<string, unknown>;
}
