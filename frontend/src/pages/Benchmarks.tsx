import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Cell,
} from "recharts";
import { listBenchmarks, runBenchmark, getBenchmarkRun } from "../api/client";
import type { BenchmarkRun } from "../types";

const COLORS = { proved: "#22c55e", failed: "#ef4444", timeout: "#f59e0b" };

export default function Benchmarks() {
  const [runs, setRuns] = useState<BenchmarkRun[]>([]);
  const [availableBenchmarks, setAvailableBenchmarks] = useState<string[]>([]);
  const [selectedBenchmark, setSelectedBenchmark] = useState("smt_arithmetic");
  const [maxProblems, setMaxProblems] = useState(10);
  const [running, setRunning] = useState(false);
  const [detail, setDetail] = useState<BenchmarkRun | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listBenchmarks().then(d => {
      setRuns(d.runs);
      setAvailableBenchmarks(d.available_benchmarks);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const handleRun = async () => {
    setRunning(true);
    try {
      const result = await runBenchmark(selectedBenchmark, maxProblems);
      setRuns(prev => [result, ...prev]);
      setDetail(result);
    } finally {
      setRunning(false);
    }
  };

  const loadDetail = async (run: BenchmarkRun) => {
    const d = await getBenchmarkRun(run.id);
    setDetail(d);
  };

  const chartData = runs.slice(0, 10).reverse().map((r, i) => ({
    name: `#${i + 1} ${r.benchmark_name}`,
    proved: r.proved,
    failed: r.failed,
    timeout: r.timeout_count,
    rate: r.success_rate,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold mb-1">Benchmarks</h1>
        <p className="text-muted text-sm">Evaluate Atlas against standard theorem proving benchmarks</p>
      </div>

      {/* Run */}
      <div className="card">
        <p className="section-title">Run Benchmark</p>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="text-xs text-muted block mb-1">Benchmark</label>
            <select
              value={selectedBenchmark}
              onChange={e => setSelectedBenchmark(e.target.value)}
              className="bg-surface border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent"
            >
              {availableBenchmarks.map(b => <option key={b} value={b}>{b}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted block mb-1">Max Problems</label>
            <input
              type="number" min={1} max={100} value={maxProblems}
              onChange={e => setMaxProblems(Number(e.target.value))}
              className="w-24 bg-surface border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent"
            />
          </div>
          <button onClick={handleRun} disabled={running} className="btn-primary">
            {running ? "Running…" : "Run Benchmark"}
          </button>
        </div>
      </div>

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="card">
          <p className="section-title">Success Rate History</p>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={chartData} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3e" />
              <XAxis dataKey="name" tick={{ fill: "#6b7280", fontSize: 10 }} />
              <YAxis tick={{ fill: "#6b7280", fontSize: 10 }} />
              <Tooltip
                contentStyle={{ background: "#1a1d27", border: "1px solid #2a2d3e", borderRadius: 8 }}
                labelStyle={{ color: "#e5e7eb" }}
              />
              <Bar dataKey="proved" name="Proved" fill={COLORS.proved} radius={[3,3,0,0]} />
              <Bar dataKey="failed" name="Failed" fill={COLORS.failed} radius={[3,3,0,0]} />
              <Bar dataKey="timeout" name="Timeout" fill={COLORS.timeout} radius={[3,3,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Run list */}
      <div className="card">
        <p className="section-title">Benchmark Runs</p>
        {loading ? (
          <p className="text-muted animate-pulse">Loading…</p>
        ) : runs.length === 0 ? (
          <p className="text-muted text-sm">No benchmark runs yet. Run one above.</p>
        ) : (
          <div className="space-y-2">
            {runs.map(run => (
              <button
                key={run.id}
                onClick={() => loadDetail(run)}
                className="w-full text-left bg-surface border border-border rounded-lg p-3 hover:border-accent/40 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium">{run.benchmark_name}</p>
                    <p className="text-xs text-muted mt-0.5">
                      {run.proved}/{run.total_problems} proved · avg {run.avg_proof_time_ms.toFixed(0)} ms
                    </p>
                  </div>
                  <div className="text-right">
                    <p className={`text-lg font-bold ${
                      run.success_rate >= 80 ? "text-success" :
                      run.success_rate >= 50 ? "text-warn" : "text-danger"
                    }`}>
                      {run.success_rate.toFixed(1)}%
                    </p>
                    <p className="text-xs text-muted">{run.created_at?.slice(0, 10)}</p>
                  </div>
                </div>
                {/* mini bar */}
                <div className="mt-2 h-1 bg-border rounded-full overflow-hidden flex">
                  <div className="bg-success h-full" style={{ width: `${(run.proved / (run.total_problems || 1)) * 100}%` }} />
                  <div className="bg-warn h-full" style={{ width: `${(run.timeout_count / (run.total_problems || 1)) * 100}%` }} />
                  <div className="bg-danger h-full" style={{ width: `${(run.failed / (run.total_problems || 1)) * 100}%` }} />
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Detail */}
      {detail?.results && (
        <div className="card">
          <p className="section-title">{detail.benchmark_name} — Detail</p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-muted text-left">
                  <th className="pb-2 pr-4">ID</th>
                  <th className="pb-2 pr-4">Theorem</th>
                  <th className="pb-2 pr-4">Expected</th>
                  <th className="pb-2 pr-4">Got</th>
                  <th className="pb-2 pr-4">Correct</th>
                  <th className="pb-2">Time</th>
                </tr>
              </thead>
              <tbody>
                {detail.results.map(r => (
                  <tr key={r.id} className="border-b border-border/50">
                    <td className="py-2 pr-4 mono text-xs">{r.id}</td>
                    <td className="py-2 pr-4 text-xs truncate max-w-xs">{r.theorem}</td>
                    <td className="py-2 pr-4">
                      <span className="badge-gray badge">{r.expected}</span>
                    </td>
                    <td className="py-2 pr-4">
                      <span className={`badge ${
                        r.status === "proved" ? "badge-green" :
                        r.status === "counterexample" ? "badge-yellow" : "badge-red"
                      }`}>{r.status}</span>
                    </td>
                    <td className="py-2 pr-4">
                      <span className={r.correct ? "text-success" : "text-danger"}>
                        {r.correct ? "✓" : "✗"}
                      </span>
                    </td>
                    <td className="py-2 text-muted">{r.elapsed_ms.toFixed(0)} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
