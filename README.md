# Atlas

[![Tests](https://img.shields.io/github/actions/workflow/status/timjm25/Automated-Theorem-Proving-ATP-and-ITP/tests.yml?label=tests&style=flat-square)](https://github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP/actions)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?style=flat-square)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb?style=flat-square)](https://react.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![Provers](https://img.shields.io/badge/Provers-Z3%20%C2%B7%20Lean4%20%C2%B7%20Rocq%20%C2%B7%20Isabelle%20%C2%B7%20Vampire-8b5cf6?style=flat-square)](#provers)

> **Neuro-Symbolic Automated & Interactive Theorem Proving Platform**
>
> An intelligent orchestration layer over the world's leading formal proof assistants — combining ATP, ITP, symbolic reasoning, neural proof search, knowledge retrieval, and proof repair into one coherent system.

---

## The Vision

Modern AI can generate plausible-looking proofs. But plausible is not verified. Atlas enforces a hard separation:

> **LLMs are planners. Symbolic engines are the source of truth. Every proof must be machine-verified.**

This is not another proof assistant. Atlas orchestrates Lean 4, Rocq, Isabelle/HOL, Z3, Vampire, and optional LLMs through a 12-agent pipeline — from natural language problem understanding to formally verified, machine-checked proofs.

---

## Architecture

```
                          ┌─────────────────────────────────────────┐
User / API / WebSocket ──▶│           Orchestrator                  │
                          └──────────────┬──────────────────────────┘
                                         │  Sequential + parallel agent pipeline
              ┌──────────────────────────▼──────────────────────────────────────────┐
              │                                                                      │
    Phase 1: Understand + Retrieve + Plan (parallel)                                │
    ┌──────────────────────┐  ┌──────────────────────┐  ┌─────────────────────┐   │
    │ Problem Understanding│  │  Knowledge Retrieval  │  │  Strategy Planner   │   │
    │  NL / Lean / Coq /   │  │  Mathlib, AFP, HOL   │  │  ICH Q9 rank +      │   │
    │  Isabelle / SMT-LIB2 │  │  Metamath, Coq Stdlib│  │  induction/SMT/...  │   │
    └──────────────────────┘  └──────────────────────┘  └─────────────────────┘   │
              │                                                                      │
    Phase 2: Decompose + ATP (parallel provers)                                     │
    ┌──────────────────────┐  ┌──────────────────────────────────────────────────┐ │
    │    Decomposition     │  │              ATP Agent                           │ │
    │  Subgoal DAG builder │  │  Z3 · Vampire · E Prover · Lean 4 · Rocq ·      │ │
    │  Helper lemma finder │  │  Isabelle  [run in parallel, best result wins]   │ │
    └──────────────────────┘  └──────────────────────────────────────────────────┘ │
              │                                                                      │
    Phase 3: Neural Search + Interactive                                            │
    ┌──────────────────────┐  ┌──────────────────────┐                            │
    │   Neural Search      │  │  Interactive Agent   │                            │
    │  LLM tactic proposals│  │  Tactic suggestion   │                            │
    │  (never trusted as   │  │  Autocomplete goals  │                            │
    │   proof — plans only)│  │  Depth estimation    │                            │
    └──────────────────────┘  └──────────────────────┘                            │
              │                                                                      │
    Phase 4: Verify (mandatory) + Repair + Compress + Translate                    │
    ┌──────────┐ ┌──────────┐  ┌──────────────┐  ┌─────────────────────────────┐ │
    │Verification│ │Counterex│  │ Proof Repair │  │  Compression + Translation  │ │
    │MACHINE CHECK│ │ Search  │  │ Tactic patch │  │  Lean ↔ Rocq ↔ Isabelle    │ │
    │ MANDATORY  │ │Z3 model │  │ Repair only  │  │  Minimize proof length      │ │
    │            │ │ finder  │  │ broken region│  │                             │ │
    └──────────┘ └──────────┘  └──────────────┘  └─────────────────────────────┘ │
              └──────────────────────────────────────────────────────────────────────┘
```

---

## Agents

| Agent | Role |
|---|---|
| **Problem Understanding** | Parse NL, Lean 4, Rocq, Isabelle, SMT-LIB2, TPTP; detect language, domain, complexity |
| **Knowledge Retrieval** | Hybrid search (TF-IDF + semantic) over Mathlib, AFP, HOL, Metamath, Coq stdlib |
| **Strategy Planner** | Rank proof strategies (induction, contradiction, SMT, algebraic, ...) with ICH Q9-style scoring |
| **Decomposition** | Split complex theorems into subgoal DAGs with helper lemma identification |
| **ATP Agent** | Coordinate Z3, Vampire, E Prover, Lean 4, Rocq, Isabelle in parallel |
| **Neural Search** | LLM-guided tactic proposals (Anthropic Claude, OpenAI — planners only, never trusted) |
| **Interactive** | ITP tactic suggestion, goal autocomplete, proof state monitoring |
| **Verification** | **Mandatory machine verification** — every proof re-checked by formal prover |
| **Counterexample** | Z3-based counterexample search when proof fails |
| **Proof Repair** | Identify broken tactics, apply targeted patches, avoid full regeneration |
| **Proof Compression** | Minimize proof length, merge duplicate tactics, collapse trivial goals |
| **Translation** | Translate proofs between Lean 4 ↔ Rocq ↔ Isabelle ↔ SMT-LIB2 |
| **Benchmarking** | Evaluate against MiniF2F, ProofNet, custom SMT/propositional benchmarks |

---

## Provers

| Prover | Type | Integration | Languages |
|---|---|---|---|
| **Z3** | SMT Solver | Subprocess / Python API | SMT-LIB2, arithmetic, bit-vectors |
| **Lean 4** | ITP | Subprocess | Lean 4, Mathlib |
| **Rocq (Coq)** | ITP | Subprocess | Rocq/Coq, AFP |
| **Isabelle/HOL** | ITP + Sledgehammer | Subprocess | Isabelle/HOL |
| **HOL Light** | ITP | Subprocess | HOL Light |
| **Vampire** | FOL ATP | Subprocess | TPTP, FOF, CNF |
| **E Prover** | FOL ATP | Subprocess | TPTP, CNF |

All external provers are optional — Atlas degrades gracefully. Z3 is always available.

---

## Mathematical Knowledge Graph

The knowledge graph contains nodes for theorems, lemmas, axioms, and definitions from:

- **Mathlib** (Lean 4) — ~16,000+ theorems
- **Archive of Formal Proofs** (Isabelle)
- **Coq Standard Library**
- **HOL Light**
- **Metamath**
- **User** (your own theorems)

Edges encode: `depends-on`, `generalizes`, `specializes`, `rewrites`, `analogous-to`, `used-with`, `contradicts`

---

## Quick Start

```bash
# Clone
git clone https://github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP.git
cd Automated-Theorem-Proving-ATP-and-ITP

# Backend
cd backend
pip install -r requirements.txt
python -m uvicorn atlas.main:app --reload --port 8000
# → http://localhost:8000/docs

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
# → http://localhost:5173

# Or: Docker
docker-compose up --build
```

### Environment (optional)

```bash
cp .env.example .env
# Fill in ANTHROPIC_API_KEY or OPENAI_API_KEY for LLM-guided search
# Leave blank for pure symbolic proving (default)
```

---

## API

All endpoints documented at `http://localhost:8000/docs`

### Prove a Theorem

```http
POST /api/v1/proofs
Content-Type: application/json

{
  "theorem": "(declare-const x Int)(declare-const y Int)(assert (not (= (+ x y) (+ y x))))(check-sat)",
  "language": "smt2",
  "strategy": "auto",
  "timeout": 60
}
```

Response includes: status, proof text, proof steps, counterexample (if any), full agent trace, confidence score, verification method.

### WebSocket Streaming

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/prove");
ws.onopen = () => ws.send(JSON.stringify({ theorem: "...", language: "smt2" }));
ws.onmessage = (e) => console.log(JSON.parse(e.data));
// → { event: "agent_complete", agent: "atp", status: "success", elapsed_ms: 12.3 }
// → { event: "done", result: { status: "proved", proof_text: "...", ... } }
```

### Key Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/v1/proofs` | POST | Submit theorem for proof |
| `/api/v1/proofs` | GET | List all proofs |
| `/api/v1/proofs/{id}` | GET | Get proof detail with full agent trace |
| `/api/v1/knowledge/graph` | GET | Full knowledge graph (nodes + edges) |
| `/api/v1/knowledge/nodes` | GET | List theorem nodes (filterable) |
| `/api/v1/knowledge/search?q=` | GET | Search knowledge graph |
| `/api/v1/benchmarks/run` | POST | Run benchmark (minif2f / smt_arithmetic / propositional) |
| `/api/v1/status` | GET | System status, prover availability |
| `/api/v1/provers` | GET | All provers + availability |
| `/ws/prove` | WS | Real-time proof streaming |

---

## Frontend

The React + TypeScript interface provides:

| Page | What it shows |
|---|---|
| **Dashboard** | System KPIs, prover status, agent pipeline overview, recent proofs |
| **Proof Studio** | Submit theorems, live agent trace, proof output, counterexamples |
| **Library** | Browse & search the mathematical knowledge graph |
| **Knowledge Graph** | Force-directed SVG visualization of theorem relationships |
| **Benchmarks** | Run benchmarks, success rate charts, per-problem result tables |

---

## Benchmark Results (Built-in)

Atlas ships with three benchmark suites:

| Benchmark | Problems | Coverage |
|---|---|---|
| `smt_arithmetic` | 3 | Arithmetic validity, satisfiability |
| `propositional` | 3 | Propositional tautologies (p∨¬p, a→a, ...) |
| `minif2f_sample` | 3 | Mini-F2F style natural number theorems |

Run all: `POST /api/v1/benchmarks/run {"benchmark_name": "smt_arithmetic"}`

---

## Development

```bash
# Backend tests
cd backend
python -m pytest tests/ -v

# Frontend type check
cd frontend
npm run build

# Add a prover plugin
from atlas.provers.base import BaseProver
from atlas.provers.registry import register_prover

class MyProver(BaseProver):
    name = "my_prover"
    supports_languages = ["my_lang"]
    async def _prove(self, problem): ...

register_prover("my_prover", MyProver)
```

---

## Research Features

The platform includes stubs and extension points for:

- **Autonomous Mathematical Research** — identify gaps in formal libraries, generate conjectures
- **Proof Embeddings** — vector representations of proof structures for similarity search
- **Graph Neural Networks** — GNN-based proof step prediction
- **Meta-learning** — learn proof strategies across theorem domains
- **Novel Lemma Discovery** — automated generation of intermediate helper lemmas
- **Cross-Library Alignment** — map equivalent theorems across Lean/Rocq/Isabelle/HOL

Enable via: `AUTONOMOUS_MODE=true`, `CONJECTURE_GENERATION=true` in `.env`

---

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI 0.110, SQLAlchemy 2.0, SQLite (WAL) |
| Symbolic | Z3 4.x (SMT), Lean 4, Rocq, Isabelle, Vampire, E Prover |
| Neural | Anthropic Claude (optional), OpenAI GPT-4o (optional) |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| API | REST + WebSocket (real-time streaming) |
| CI | GitHub Actions (Python 3.11 + Node 20, ubuntu-latest) |
| Container | Docker + Docker Compose |

---

## Links

- **Repository**: [github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP](https://github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP)
- **Wiki**: [github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP/wiki](https://github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP/wiki)
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Issues**: [github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP/issues](https://github.com/timjm25/Automated-Theorem-Proving-ATP-and-ITP/issues)

---

## License

[MIT](LICENSE) © 2026 Tim Maguire
