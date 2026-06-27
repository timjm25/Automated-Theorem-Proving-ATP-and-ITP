import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getStatus, listProofs } from "../api/client";
import type { SystemStatus, ProofResponse } from "../types";

function KPITile({ value, label, color = "text-gray-100" }: { value: string | number; label: string; color?: string }) {
  return (
    <div className="kpi-tile">
      <div className={`kpi-value ${color}`}>{value}</div>
      <div className="kpi-label">{label}</div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    proved:         "badge-green",
    failed:         "badge-red",
    counterexample: "badge-yellow",
    timeout:        "badge-red",
    running:        "badge-blue",
  };
  return <span className={`badge ${cls[status] ?? "badge-gray"}`}>{status}</span>;
}

export default function Dashboard() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [recentProofs, setRecentProofs] = useState<ProofResponse[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getStatus(), listProofs(5)]).then(([s, p]) => {
      setStatus(s);
      setRecentProofs(p.proofs);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const successRate = status
    ? status.total_proofs > 0
      ? ((status.proved_count / status.total_proofs) * 100).toFixed(1)
      : "0.0"
    : "—";

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold mb-1">Dashboard</h1>
        <p className="text-muted text-sm">Atlas Neuro-Symbolic Theorem Proving Platform</p>
      </div>

      {loading ? (
        <div className="text-muted animate-pulse">Loading system status…</div>
      ) : (
        <>
          {/* KPI row */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <KPITile value={status?.total_proofs ?? 0} label="Total Proofs" />
            <KPITile value={status?.proved_count ?? 0} label="Proved" color="text-success" />
            <KPITile value={`${successRate}%`} label="Success Rate" color="text-accent" />
            <KPITile value={status?.knowledge_nodes ?? 0} label="Knowledge Nodes" />
            <KPITile value={status?.knowledge_edges ?? 0} label="Graph Edges" />
            <KPITile value={status?.benchmark_runs ?? 0} label="Benchmark Runs" />
            <KPITile value={status?.failed_count ?? 0} label="Failed" color="text-danger" />
            <KPITile
              value={status?.available_provers.filter(p => p.available).length ?? 0}
              label="Live Provers"
              color="text-success"
            />
          </div>

          {/* Prover status */}
          <div className="card">
            <p className="section-title">Prover Status</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {status?.available_provers.map(p => (
                <div key={p.name} className="flex items-center gap-2 bg-surface rounded-lg p-3 border border-border">
                  <div className={`w-2 h-2 rounded-full ${p.available ? "bg-success" : "bg-danger"}`} />
                  <div>
                    <p className="text-sm font-medium capitalize">{p.name}</p>
                    <p className="text-xs text-muted">{p.supports_languages.join(", ")}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Quick actions */}
          <div className="card">
            <p className="section-title">Quick Actions</p>
            <div className="flex flex-wrap gap-3">
              <Link to="/studio" className="btn-primary">Submit Theorem</Link>
              <Link to="/benchmarks" className="btn-ghost">Run Benchmark</Link>
              <Link to="/graph" className="btn-ghost">Explore Knowledge Graph</Link>
              <Link to="/library" className="btn-ghost">Browse Library</Link>
            </div>
          </div>

          {/* Architecture overview */}
          <div className="card">
            <p className="section-title">Agent Pipeline</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
              {[
                { name: "Problem Understanding", desc: "Parse NL/Lean/Coq/SMT-LIB2/TPTP", color: "text-blue-400" },
                { name: "Knowledge Retrieval", desc: "Mathlib, AFP, Metamath, HOL", color: "text-purple-400" },
                { name: "Strategy Planner", desc: "Rank proof strategies", color: "text-cyan-400" },
                { name: "Decomposition", desc: "Split into subgoals (DAG)", color: "text-teal-400" },
                { name: "ATP Agent", desc: "Z3 · Vampire · E Prover", color: "text-green-400" },
                { name: "Neural Search", desc: "LLM-guided tactic proposals", color: "text-yellow-400" },
                { name: "Verification", desc: "Machine-check every proof", color: "text-orange-400" },
                { name: "Proof Repair", desc: "Identify & fix broken tactics", color: "text-pink-400" },
              ].map(a => (
                <div key={a.name} className="bg-surface border border-border rounded-lg p-3">
                  <p className={`font-medium mb-0.5 ${a.color}`}>{a.name}</p>
                  <p className="text-muted">{a.desc}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Recent proofs */}
          {recentProofs.length > 0 && (
            <div className="card">
              <p className="section-title">Recent Proofs</p>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-border text-muted text-left">
                      <th className="pb-2 pr-4">Theorem</th>
                      <th className="pb-2 pr-4">Language</th>
                      <th className="pb-2 pr-4">Status</th>
                      <th className="pb-2 pr-4">Confidence</th>
                      <th className="pb-2">Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentProofs.map(p => (
                      <tr key={p.proof_id} className="border-b border-border/50 hover:bg-card/50">
                        <td className="py-2 pr-4 mono truncate max-w-xs">{p.theorem?.slice(0, 60)}…</td>
                        <td className="py-2 pr-4 text-muted">{p.language}</td>
                        <td className="py-2 pr-4"><StatusBadge status={p.status} /></td>
                        <td className="py-2 pr-4 text-muted">{(p.confidence * 100).toFixed(0)}%</td>
                        <td className="py-2 text-muted">{p.elapsed_ms?.toFixed(0)} ms</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
