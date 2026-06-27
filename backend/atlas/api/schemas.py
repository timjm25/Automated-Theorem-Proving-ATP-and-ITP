from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


class ProofRequest(BaseModel):
    theorem: str = Field(..., min_length=1, description="Theorem statement (NL, Lean 4, Coq, SMT-LIB2, ...)")
    language: str = Field("auto", description="Input language: auto|lean4|coq|isabelle|smt2|tptp|nl")
    strategy: str = Field("auto", description="Proof strategy hint: auto|induction|smt|contradiction|...")
    timeout: int = Field(120, ge=5, le=600, description="Proof timeout in seconds")
    target_language: str | None = Field(None, description="Translate proof to this language")
    benchmark: bool = Field(False, description="Include in benchmark tracking")


class ProofResponse(BaseModel):
    proof_id: str
    status: str
    theorem: str
    language: str
    domain: str
    proof_text: str | None
    proof_steps: list[str]
    counterexample: dict[str, Any] | None
    agents_trace: list[dict[str, Any]]
    provers_used: list[str]
    confidence: float
    elapsed_ms: float
    retrieved_lemmas: list[dict[str, Any]]
    ranked_strategies: list[dict[str, Any]]
    tactic_suggestions: list[str]
    translated_proof: str | None
    verification_method: str


class TheoremNodeRequest(BaseModel):
    name: str
    statement: str
    node_type: str = "theorem"
    library: str = "user"
    language: str = "lean4"
    domain: str = "general"
    tags: list[str] = Field(default_factory=list)


class TheoremEdgeRequest(BaseModel):
    source_id: str
    target_id: str
    relation: str
    weight: float = 1.0


class BenchmarkRequest(BaseModel):
    benchmark_name: str = "smt_arithmetic"
    max_problems: int = Field(10, ge=1, le=1000)


class ProverStatus(BaseModel):
    name: str
    available: bool
    supports_languages: list[str]


class SystemStatus(BaseModel):
    version: str
    total_proofs: int
    proved_count: int
    failed_count: int
    knowledge_nodes: int
    knowledge_edges: int
    available_provers: list[ProverStatus]
    benchmark_runs: int
