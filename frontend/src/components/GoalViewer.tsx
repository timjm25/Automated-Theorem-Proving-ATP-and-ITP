interface Props {
  goals: string[];
  tactics?: string[];
  title?: string;
}

export default function GoalViewer({ goals, tactics = [], title = "Proof Goals" }: Props) {
  return (
    <div className="card">
      <p className="section-title">{title}</p>
      <div className="space-y-2">
        {goals.map((g, i) => (
          <div key={i} className="proof-block">
            <span className="text-muted">⊢ </span>
            {g}
          </div>
        ))}
        {goals.length === 0 && (
          <p className="text-muted text-sm italic">No goals</p>
        )}
      </div>
      {tactics.length > 0 && (
        <div className="mt-3">
          <p className="text-xs text-muted uppercase tracking-wide mb-2">Tactic Suggestions</p>
          <div className="flex flex-wrap gap-1.5">
            {tactics.map((t, i) => (
              <span key={i} className="font-mono text-xs bg-card border border-border rounded px-2 py-1 text-accent">
                {t}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
