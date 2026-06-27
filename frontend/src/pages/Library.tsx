import { useEffect, useState, useCallback } from "react";
import { listNodes, searchNodes } from "../api/client";
import type { TheoremNode } from "../types";

const DOMAINS = ["", "number_theory", "algebra", "analysis", "logic", "combinatorics", "category_theory"];
const TYPES   = ["", "theorem", "lemma", "axiom", "definition"];
const LIBS    = ["", "mathlib", "afp", "coq_stdlib", "isabelle_hol", "hol_light", "metamath_set", "user"];

export default function Library() {
  const [nodes, setNodes] = useState<TheoremNode[]>([]);
  const [total, setTotal] = useState(0);
  const [domain, setDomain] = useState("");
  const [nodeType, setNodeType] = useState("");
  const [library, setLibrary] = useState("");
  const [q, setQ] = useState("");
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const limit = 20;

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { limit, offset };
      if (domain)   params.domain    = domain;
      if (nodeType) params.node_type = nodeType;
      if (library)  params.library   = library;
      if (q)        params.q         = q;
      const res = await listNodes(params);
      setNodes(res.nodes);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [domain, nodeType, library, q, offset]);

  useEffect(() => { load(); }, [load]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setOffset(0);
    load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold mb-1">Theorem Library</h1>
        <p className="text-muted text-sm">Browse the mathematical knowledge graph — Mathlib, AFP, HOL, Coq, Metamath</p>
      </div>

      {/* Filters */}
      <form onSubmit={handleSearch} className="card flex flex-wrap gap-3 items-end">
        <div>
          <label className="text-xs text-muted block mb-1">Search</label>
          <input
            value={q}
            onChange={e => setQ(e.target.value)}
            placeholder="theorem name or statement…"
            className="bg-surface border border-border rounded-lg px-3 py-2 text-sm w-56 focus:outline-none focus:border-accent"
          />
        </div>
        {[
          { label: "Domain",    value: domain,    set: setDomain,    opts: DOMAINS },
          { label: "Type",      value: nodeType,  set: setNodeType,  opts: TYPES },
          { label: "Library",   value: library,   set: setLibrary,   opts: LIBS },
        ].map(({ label, value, set, opts }) => (
          <div key={label}>
            <label className="text-xs text-muted block mb-1">{label}</label>
            <select
              value={value}
              onChange={e => { set(e.target.value); setOffset(0); }}
              className="bg-surface border border-border rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent"
            >
              {opts.map(o => <option key={o} value={o}>{o || "— all —"}</option>)}
            </select>
          </div>
        ))}
        <button type="submit" className="btn-primary">Search</button>
      </form>

      <div className="text-sm text-muted">{total} theorems found</div>

      {loading ? (
        <div className="text-muted animate-pulse">Loading…</div>
      ) : (
        <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
          {nodes.map(n => (
            <div key={n.id} className="card hover:border-accent/40 transition-colors">
              <div className="flex items-start justify-between gap-2 mb-2">
                <p className="font-mono text-sm text-accent font-medium truncate">{n.name}</p>
                <div className="flex gap-1 shrink-0">
                  <span className="badge-gray badge">{n.node_type}</span>
                </div>
              </div>
              <div className="proof-block text-xs line-clamp-3">{n.statement}</div>
              <div className="flex gap-2 mt-2 flex-wrap">
                <span className="badge-blue badge">{n.library}</span>
                <span className="badge-gray badge">{n.language}</span>
                <span className="badge-gray badge">{n.domain}</span>
              </div>
              {n.tags?.length > 0 && (
                <div className="flex gap-1 mt-1 flex-wrap">
                  {n.tags.slice(0, 3).map(t => (
                    <span key={t} className="text-xs text-muted">#{t}</span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > limit && (
        <div className="flex items-center gap-3">
          <button
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - limit))}
            className="btn-ghost"
          >
            Previous
          </button>
          <span className="text-sm text-muted">
            {offset + 1}–{Math.min(offset + limit, total)} of {total}
          </span>
          <button
            disabled={offset + limit >= total}
            onClick={() => setOffset(offset + limit)}
            className="btn-ghost"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
