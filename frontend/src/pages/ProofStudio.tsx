import { useState, useCallback } from "react";
import { submitProof } from "../api/client";
import type { ProofResponse, AgentTrace } from "../types";
import AgentTimeline from "../components/AgentTimeline";
import GoalViewer from "../components/GoalViewer";

const EXAMPLES = [
  {
    label: "Add. Commutativity (SMT-LIB2)",
    theorem: "(declare-const x Int)\n(declare-const y Int)\n(assert (not (= (+ x y) (+ y x))))\n(check-sat)",
    language: "smt2",
  },
  {
    label: "Contradiction (SMT-LIB2)",
    theorem: "(declare-const x Int)\n(assert (and (> x 0) (< x 0)))\n(check-sat)",
    language: "smt2",
  },
  {
    label: "Lean 4 — add_comm",
    theorem: "theorem add_comm : ∀ n m : ℕ, n + m = m + n := by\n  intro n m\n  induction n with\n  | zero => simp\n  | succ n ih => simp [Nat.succ_add, ih]",
    language: "lean4",
  },
  {
    label: "Natural Language",
    theorem: "For all natural numbers n and m, n + m = m + n (commutativity of addition)",
    language: "nl",
  },
];

function StatusBadge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    proved:         "badge-green",
    failed:         "badge-red",
    counterexample: "badge-yellow",
    timeout:        "badge-red",
  };
  return <span className={`badge ${cls[status] ?? "badge-gray"} text-sm px-3 py-1`}>{status}</span>;
}

export default function ProofStudio() {
  const [theorem, setTheorem] = useState("");
  const [language, setLanguage] = useState("auto");
  const [strategy, setStrategy] = useState("auto");
  const [timeout, setTimeout_] = useState(60);
  const [targetLang, setTargetLang] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ProofResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = useCallback(async () => {
    if (!theorem.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await submitProof({
        theorem,
        language,
        strategy,
        timeout,
        target_language: targetLang || undefined,
      });
      setResult(res);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }, [theorem, language, strategy, timeout, targetLang]);

  const loadExample = (ex: typeof EXAMPLES[0]) => {
    setTheorem(ex.theorem);
    setLanguage(ex.language);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold mb-1">Proof Studio</h1>
        <p className="text-muted text-sm">Submit theorems and watch the agent pipeline in real time</p>
      </div>

      {/* Input */}
      <div className="card space-y-4">
        <div className="flex flex-wrap gap-2">
          <span className="text-xs text-muted self-center">Examples:</span>
          {EXAMPLES.map(ex => (
            <button
              key={ex.label}
              onClick={() => loadExample(ex)}
              className="text-xs border border-border rounded px-2 py-1 hover:border-accent hover:text-accent text-muted transition-colors"
            >
              {ex.label}
            </button>
          ))}
        </div>

        <textarea
          value={theorem}
          onChange={e => setTheorem(e.target.value)}
          placeholder="Enter theorem: natural language, Lean 4, Rocq, Isabelle, SMT-LIB2, or TPTP..."
          className="w-full h-40 bg-surface border border-border rounded-lg p-3 font-mono text-sm text-gray-100 placeholder-muted resize-y focus:outline-none focus:border-accent"
        />

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div>
            <label className="text-xs text-muted block mb-1">Language</label>
            <select
              value={language}
              onChange={e => setLanguage(e.target.value)}
              className="w-full bg-surface border border-border rounded-lg px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-accent"
            >
              {["auto","lean4","coq","isabelle","smt2","tptp","nl","hol","metamath"].map(l => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted block mb-1">Strategy</label>
            <select
              value={strategy}
              onChange={e => setStrategy(e.target.value)}
              className="w-full bg-surface border border-border rounded-lg px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-accent"
            >
              {["auto","induction","smt_discharge","contradiction","rewriting","case_analysis","algebraic","decide"].map(s => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted block mb-1">Timeout (s)</label>
            <input
              type="number"
              value={timeout}
              onChange={e => setTimeout_(Number(e.target.value))}
              min={5} max={300}
              className="w-full bg-surface border border-border rounded-lg px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-accent"
            />
          </div>
          <div>
            <label className="text-xs text-muted block mb-1">Translate to</label>
            <select
              value={targetLang}
              onChange={e => setTargetLang(e.target.value)}
              className="w-full bg-surface border border-border rounded-lg px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-accent"
            >
              <option value="">— none —</option>
              {["lean4","rocq","isabelle","smt2"].map(l => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>
        </div>

        <button
          onClick={handleSubmit}
          disabled={loading || !theorem.trim()}
          className="btn-primary w-full sm:w-auto"
        >
          {loading ? "Proving…" : "Prove Theorem"}
        </button>
      </div>

      {error && (
        <div className="card border-danger/50 bg-danger/5 text-danger text-sm">
          Error: {error}
        </div>
      )}

      {/* Result */}
      {result && (
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Left: result summary + proof */}
          <div className="space-y-4">
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <p className="section-title mb-0">Result</p>
                <StatusBadge status={result.status} />
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between"><span className="text-muted">Domain</span><span>{result.domain}</span></div>
                <div className="flex justify-between"><span className="text-muted">Language</span><span>{result.language}</span></div>
                <div className="flex justify-between"><span className="text-muted">Provers used</span><span>{result.provers_used.join(", ") || "—"}</span></div>
                <div className="flex justify-between"><span className="text-muted">Verification</span><span>{result.verification_method}</span></div>
                <div className="flex justify-between"><span className="text-muted">Confidence</span><span>{(result.confidence * 100).toFixed(0)}%</span></div>
                <div className="flex justify-between"><span className="text-muted">Time</span><span>{result.elapsed_ms.toFixed(1)} ms</span></div>
              </div>
            </div>

            {result.proof_text && (
              <div className="card">
                <p className="section-title">Proof</p>
                <div className="proof-block">{result.proof_text}</div>
              </div>
            )}

            {result.counterexample && (
              <div className="card border-warn/50">
                <p className="section-title text-warn">Counterexample Found</p>
                <div className="proof-block">
                  {Object.entries(result.counterexample).map(([k, v]) =>
                    `${k} = ${v}`
                  ).join("\n")}
                </div>
              </div>
            )}

            {result.translated_proof && (
              <div className="card">
                <p className="section-title">Translated Proof</p>
                <div className="proof-block">{result.translated_proof}</div>
              </div>
            )}

            {result.retrieved_lemmas.length > 0 && (
              <div className="card">
                <p className="section-title">Retrieved Lemmas</p>
                <div className="space-y-2">
                  {result.retrieved_lemmas.slice(0, 4).map((l, i) => (
                    <div key={i} className="bg-surface border border-border rounded p-2">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-xs font-medium text-accent mono">{l.name}</span>
                        <span className="badge-gray badge">{l.library}</span>
                        <span className="ml-auto text-xs text-muted">{(l.similarity * 100).toFixed(0)}%</span>
                      </div>
                      <p className="text-xs mono text-gray-300">{l.statement}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <GoalViewer
              goals={result.proof_steps.length > 0 ? result.proof_steps : [result.theorem.slice(0, 200)]}
              tactics={result.tactic_suggestions.slice(0, 6)}
              title="Goals & Tactics"
            />
          </div>

          {/* Right: agent timeline */}
          <div className="card">
            <p className="section-title">Agent Pipeline Trace</p>
            <AgentTimeline trace={result.agents_trace as AgentTrace[]} />
          </div>
        </div>
      )}
    </div>
  );
}
