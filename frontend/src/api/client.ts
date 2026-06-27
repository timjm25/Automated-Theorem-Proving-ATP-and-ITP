import type {
  ProofRequest, ProofResponse, GraphData,
  BenchmarkRun, SystemStatus, TheoremNode,
} from "../types";

const BASE = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json() as Promise<T>;
}

// ── Proofs ─────────────────────────────────────────────────────────────────
export const submitProof = (req: ProofRequest) =>
  request<ProofResponse>("/proofs", { method: "POST", body: JSON.stringify(req) });

export const listProofs = (limit = 20, offset = 0) =>
  request<{ proofs: ProofResponse[]; total: number }>(`/proofs?limit=${limit}&offset=${offset}`);

export const getProof = (id: string) =>
  request<ProofResponse>(`/proofs/${id}`);

// ── Knowledge ──────────────────────────────────────────────────────────────
export const getGraph = (limit = 200) =>
  request<GraphData>(`/knowledge/graph?limit=${limit}`);

export const listNodes = (params: Record<string, string | number> = {}) => {
  const q = new URLSearchParams(
    Object.entries(params).map(([k, v]) => [k, String(v)])
  ).toString();
  return request<{ nodes: TheoremNode[]; total: number }>(`/knowledge/nodes?${q}`);
};

export const searchNodes = (q: string) =>
  request<{ results: TheoremNode[] }>(`/knowledge/search?q=${encodeURIComponent(q)}`);

export const knowledgeStats = () =>
  request<{ nodes: number; edges: number }>("/knowledge/stats");

// ── Benchmarks ─────────────────────────────────────────────────────────────
export const listBenchmarks = () =>
  request<{ runs: BenchmarkRun[]; available_benchmarks: string[] }>("/benchmarks");

export const runBenchmark = (name: string, max = 10) =>
  request<BenchmarkRun>("/benchmarks/run", {
    method: "POST",
    body: JSON.stringify({ benchmark_name: name, max_problems: max }),
  });

export const getBenchmarkRun = (id: string) =>
  request<BenchmarkRun>(`/benchmarks/${id}`);

// ── System ─────────────────────────────────────────────────────────────────
export const getStatus = () => request<SystemStatus>("/status");
export const listProvers = () =>
  request<{ provers: SystemStatus["available_provers"] }>("/provers");
