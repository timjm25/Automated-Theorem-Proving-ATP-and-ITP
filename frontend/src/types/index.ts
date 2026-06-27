export interface ProofRequest {
  theorem: string;
  language?: string;
  strategy?: string;
  timeout?: number;
  target_language?: string;
}

export interface AgentTrace {
  agent_id: string;
  agent_type: string;
  status: "idle" | "running" | "success" | "failed" | "timeout" | "skipped";
  output: Record<string, unknown>;
  elapsed_ms: number;
  error?: string;
}

export interface ProofResponse {
  proof_id: string;
  status: "proved" | "failed" | "counterexample" | "timeout" | "queued" | "running";
  theorem: string;
  language: string;
  domain: string;
  proof_text?: string;
  proof_steps: string[];
  counterexample?: Record<string, string>;
  agents_trace: AgentTrace[];
  provers_used: string[];
  confidence: number;
  elapsed_ms: number;
  retrieved_lemmas: Array<{
    name: string;
    statement: string;
    library: string;
    similarity: number;
  }>;
  ranked_strategies: Array<{ name: string; description: string }>;
  tactic_suggestions: string[];
  translated_proof?: string;
  verification_method: string;
}

export interface TheoremNode {
  id: string;
  name: string;
  statement: string;
  node_type: "theorem" | "lemma" | "axiom" | "definition";
  library: string;
  language: string;
  domain: string;
  tags: string[];
  uses_count: number;
  created_at?: string;
}

export interface TheoremEdge {
  id: string;
  source: string;
  target: string;
  relation: string;
  weight: number;
}

export interface GraphData {
  nodes: TheoremNode[];
  edges: TheoremEdge[];
}

export interface BenchmarkResult {
  id: string;
  theorem: string;
  status: string;
  expected: string;
  correct: boolean;
  elapsed_ms: number;
}

export interface BenchmarkRun {
  id: string;
  benchmark_name: string;
  total_problems: number;
  proved: number;
  failed: number;
  timeout_count: number;
  success_rate: number;
  avg_proof_time_ms: number;
  provers_used: string[];
  created_at?: string;
  results?: BenchmarkResult[];
}

export interface SystemStatus {
  version: string;
  total_proofs: number;
  proved_count: number;
  failed_count: number;
  knowledge_nodes: number;
  knowledge_edges: number;
  available_provers: Array<{ name: string; available: boolean; supports_languages: string[] }>;
  benchmark_runs: number;
}

export type ProverName = "z3" | "lean4" | "rocq" | "isabelle" | "vampire" | "eprover";
