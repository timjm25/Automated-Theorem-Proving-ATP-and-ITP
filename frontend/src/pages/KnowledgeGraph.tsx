import { useEffect, useRef, useState } from "react";
import { getGraph, knowledgeStats } from "../api/client";
import type { GraphData, TheoremNode, TheoremEdge } from "../types";

const DOMAIN_COLORS: Record<string, string> = {
  number_theory: "#6366f1",
  algebra:       "#22c55e",
  analysis:      "#f59e0b",
  logic:         "#ef4444",
  combinatorics: "#8b5cf6",
  topology:      "#14b8a6",
  category_theory: "#ec4899",
  general:       "#6b7280",
};

const LIB_SHAPES: Record<string, string> = {
  mathlib:     "circle",
  afp:         "rect",
  coq_stdlib:  "diamond",
  isabelle_hol:"triangle",
  hol_light:   "star",
  metamath_set:"pentagon",
};

interface SvgNode extends TheoremNode {
  x: number;
  y: number;
}

function forceLayout(nodes: TheoremNode[], edges: TheoremEdge[], w: number, h: number): SvgNode[] {
  const pos: SvgNode[] = nodes.map((n, i) => ({
    ...n,
    x: w / 2 + (Math.cos((i / nodes.length) * 2 * Math.PI) * Math.min(w, h) * 0.38),
    y: h / 2 + (Math.sin((i / nodes.length) * 2 * Math.PI) * Math.min(w, h) * 0.38),
  }));

  // Simple spring simulation (20 iterations)
  for (let iter = 0; iter < 20; iter++) {
    // Repulsion
    for (let i = 0; i < pos.length; i++) {
      for (let j = i + 1; j < pos.length; j++) {
        const dx = pos[i].x - pos[j].x;
        const dy = pos[i].y - pos[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = 2000 / (dist * dist);
        pos[i].x += (dx / dist) * force;
        pos[i].y += (dy / dist) * force;
        pos[j].x -= (dx / dist) * force;
        pos[j].y -= (dy / dist) * force;
      }
    }
    // Attraction along edges
    const nodeIdx = Object.fromEntries(pos.map((n, i) => [n.id, i]));
    for (const e of edges) {
      const si = nodeIdx[e.source];
      const ti = nodeIdx[e.target];
      if (si === undefined || ti === undefined) continue;
      const dx = pos[ti].x - pos[si].x;
      const dy = pos[ti].y - pos[si].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1;
      const force = (dist - 120) * 0.05;
      pos[si].x += (dx / dist) * force;
      pos[si].y += (dy / dist) * force;
      pos[ti].x -= (dx / dist) * force;
      pos[ti].y -= (dy / dist) * force;
    }
    // Clamp to canvas
    for (const n of pos) {
      n.x = Math.max(30, Math.min(w - 30, n.x));
      n.y = Math.max(30, Math.min(h - 30, n.y));
    }
  }

  return pos;
}

export default function KnowledgeGraphPage() {
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [stats, setStats] = useState<{ nodes: number; edges: number } | null>(null);
  const [selected, setSelected] = useState<TheoremNode | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const svgRef = useRef<SVGSVGElement>(null);
  const W = 900, H = 600;

  useEffect(() => {
    Promise.all([getGraph(120), knowledgeStats()]).then(([g, s]) => {
      setGraphData(g);
      setStats(s);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const nodes = graphData ? forceLayout(
    graphData.nodes.filter(n =>
      !search || n.name.toLowerCase().includes(search.toLowerCase()) ||
      n.domain.toLowerCase().includes(search.toLowerCase())
    ).slice(0, 80),
    graphData.edges,
    W, H,
  ) : [];

  const nodeIdx = Object.fromEntries(nodes.map((n, i) => [n.id, i]));

  const edges = graphData?.edges.filter(e =>
    nodeIdx[e.source] !== undefined && nodeIdx[e.target] !== undefined
  ) ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold mb-1">Knowledge Graph</h1>
        <p className="text-muted text-sm">Mathematical theorem relationships across Mathlib, AFP, HOL, Metamath, and Coq</p>
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Filter by name or domain…"
          className="bg-surface border border-border rounded-lg px-3 py-2 text-sm w-60 focus:outline-none focus:border-accent"
        />
        {stats && (
          <div className="flex gap-4 text-sm text-muted">
            <span><span className="text-gray-100 font-medium">{stats.nodes}</span> nodes</span>
            <span><span className="text-gray-100 font-medium">{stats.edges}</span> edges</span>
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          {Object.entries(DOMAIN_COLORS).map(([d, c]) => (
            <span key={d} className="flex items-center gap-1 text-xs text-muted">
              <span className="w-2 h-2 rounded-full inline-block" style={{ backgroundColor: c }} />
              {d.replace(/_/g, " ")}
            </span>
          ))}
        </div>
      </div>

      <div className="card p-0 overflow-hidden">
        {loading ? (
          <div className="h-96 flex items-center justify-center text-muted animate-pulse">Loading graph…</div>
        ) : (
          <svg
            ref={svgRef}
            viewBox={`0 0 ${W} ${H}`}
            className="w-full"
            style={{ height: "600px" }}
          >
            <defs>
              <marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
                <path d="M0,0 L0,6 L6,3 z" fill="#4a4d5e" />
              </marker>
            </defs>
            {/* Edges */}
            {edges.map((e, i) => {
              const s = nodes[nodeIdx[e.source]];
              const t = nodes[nodeIdx[e.target]];
              if (!s || !t) return null;
              return (
                <line key={i}
                  x1={s.x} y1={s.y} x2={t.x} y2={t.y}
                  stroke="#2a2d3e" strokeWidth="1.5"
                  markerEnd="url(#arrow)"
                  opacity="0.6"
                />
              );
            })}
            {/* Nodes */}
            {nodes.map(n => {
              const color = DOMAIN_COLORS[n.domain] ?? DOMAIN_COLORS.general;
              const isSelected = selected?.id === n.id;
              return (
                <g key={n.id} transform={`translate(${n.x},${n.y})`}
                  onClick={() => setSelected(n)}
                  className="cursor-pointer"
                >
                  <circle
                    r={isSelected ? 9 : 6}
                    fill={color}
                    stroke={isSelected ? "#fff" : "transparent"}
                    strokeWidth="2"
                    opacity={0.85}
                  />
                  <text y={-10} textAnchor="middle" fontSize="8" fill="#9ca3af" className="select-none">
                    {n.name.length > 20 ? n.name.slice(0, 20) + "…" : n.name}
                  </text>
                </g>
              );
            })}
          </svg>
        )}
      </div>

      {/* Selected node detail */}
      {selected && (
        <div className="card border-accent/40">
          <div className="flex items-start justify-between">
            <div>
              <p className="font-mono text-accent font-semibold">{selected.name}</p>
              <div className="flex gap-2 mt-1 flex-wrap">
                <span className="badge-blue badge">{selected.library}</span>
                <span className="badge-gray badge">{selected.language}</span>
                <span className="badge-gray badge">{selected.node_type}</span>
                <span className="badge-gray badge">{selected.domain}</span>
              </div>
            </div>
            <button onClick={() => setSelected(null)} className="text-muted hover:text-gray-200 text-xl leading-none">×</button>
          </div>
          <div className="mt-3 proof-block">{selected.statement}</div>
          {selected.tags?.length > 0 && (
            <div className="mt-2 flex gap-1 flex-wrap">
              {selected.tags.map(t => (
                <span key={t} className="badge-gray badge">{t}</span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
