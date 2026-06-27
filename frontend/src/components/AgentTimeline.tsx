import type { AgentTrace } from "../types";

const AGENT_LABELS: Record<string, string> = {
  problem_understanding: "Problem Understanding",
  knowledge_retrieval:   "Knowledge Retrieval",
  strategy_planner:      "Strategy Planner",
  decomposition:         "Decomposition",
  atp:                   "ATP (Z3 / Vampire / E)",
  neural_search:         "Neural Search",
  interactive:           "Interactive Agent",
  verification:          "Verification",
  counterexample:        "Counterexample Search",
  proof_repair:          "Proof Repair",
  proof_compression:     "Proof Compression",
  translation:           "Translation",
};

const STATUS_COLORS: Record<string, string> = {
  success: "border-success text-success bg-success/10",
  failed:  "border-danger  text-danger  bg-danger/10",
  timeout: "border-warn    text-warn    bg-warn/10",
  skipped: "border-border  text-muted   bg-card",
  running: "border-accent  text-accent  bg-accent/10 animate-pulse",
};

interface Props {
  trace: AgentTrace[];
  activeAgent?: string;
}

export default function AgentTimeline({ trace, activeAgent }: Props) {
  return (
    <div className="space-y-2">
      {trace.map((step, i) => {
        const isActive = step.agent_type === activeAgent;
        const colorClass = isActive
          ? STATUS_COLORS.running
          : STATUS_COLORS[step.status] ?? STATUS_COLORS.skipped;
        const label = AGENT_LABELS[step.agent_type] ?? step.agent_type;

        return (
          <div key={i} className="agent-step">
            <div className={`flex items-start gap-3 border rounded-lg p-3 ${colorClass}`}>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-sm">{label}</span>
                  <span className={`badge ${colorClass} capitalize`}>{step.status}</span>
                  <span className="text-xs text-muted ml-auto">
                    {step.elapsed_ms.toFixed(0)} ms
                  </span>
                </div>
                {step.error && (
                  <p className="text-xs mt-1 text-danger opacity-80">{step.error}</p>
                )}
                {step.status === "success" && step.agent_type === "atp" && (
                  <p className="text-xs mt-1 text-muted">
                    Provers: {(step.output?.provers_tried as string[] | undefined)?.join(", ") ?? "—"}
                    {" · "}
                    {(step.output?.proved as boolean) ? "✓ Proved" : "✗ Not proved"}
                  </p>
                )}
                {step.status === "success" && step.agent_type === "strategy_planner" && (
                  <p className="text-xs mt-1 text-muted">
                    Strategy: {(step.output?.primary_strategy as string) ?? "—"}
                  </p>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
