from __future__ import annotations
import datetime
import uuid
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean,
    DateTime, ForeignKey, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from atlas.db.database import Base


def _uid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime.datetime:
    return datetime.datetime.utcnow()


class Proof(Base):
    __tablename__ = "proofs"

    id = Column(String, primary_key=True, default=_uid)
    theorem = Column(Text, nullable=False)
    language = Column(String(32), default="auto")
    strategy = Column(String(64), default="auto")
    status = Column(
        SAEnum("queued", "running", "proved", "failed",
               "counterexample", "timeout", name="proof_status"),
        default="queued",
    )
    proof_text = Column(Text)
    proof_steps = Column(JSON)            # list of step dicts
    counterexample = Column(JSON)
    agents_trace = Column(JSON)           # list of AgentResult dicts
    provers_used = Column(JSON)           # list of prover names
    confidence = Column(Float, default=0.0)
    elapsed_ms = Column(Float, default=0.0)
    error = Column(Text)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    subgoals = relationship("Subgoal", back_populates="proof", cascade="all, delete")


class Subgoal(Base):
    __tablename__ = "subgoals"

    id = Column(String, primary_key=True, default=_uid)
    proof_id = Column(String, ForeignKey("proofs.id"), nullable=False)
    goal_text = Column(Text, nullable=False)
    status = Column(String(32), default="open")
    tactic = Column(Text)
    parent_id = Column(String, ForeignKey("subgoals.id"))
    depth = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)

    proof = relationship("Proof", back_populates="subgoals")


class TheoremNode(Base):
    """Knowledge graph node — a definition, lemma, axiom, or theorem."""
    __tablename__ = "theorem_nodes"

    id = Column(String, primary_key=True, default=_uid)
    name = Column(String(256), nullable=False, index=True)
    statement = Column(Text, nullable=False)
    proof_sketch = Column(Text)
    node_type = Column(String(32), default="theorem")   # theorem|lemma|axiom|definition
    library = Column(String(128), default="user")       # mathlib|afp|coq|hol|metamath|user
    language = Column(String(32), default="lean4")
    domain = Column(String(128))
    tags = Column(JSON)
    embedding_vec = Column(JSON)    # simple TF-IDF vector for retrieval
    uses_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)

    outgoing = relationship("TheoremEdge", foreign_keys="TheoremEdge.source_id",
                            back_populates="source", cascade="all, delete")
    incoming = relationship("TheoremEdge", foreign_keys="TheoremEdge.target_id",
                            back_populates="target", cascade="all, delete")


class TheoremEdge(Base):
    """Knowledge graph edge between theorem nodes."""
    __tablename__ = "theorem_edges"

    id = Column(String, primary_key=True, default=_uid)
    source_id = Column(String, ForeignKey("theorem_nodes.id"), nullable=False)
    target_id = Column(String, ForeignKey("theorem_nodes.id"), nullable=False)
    relation = Column(String(64), nullable=False)   # depends-on|generalizes|rewrites|...
    weight = Column(Float, default=1.0)

    source = relationship("TheoremNode", foreign_keys=[source_id], back_populates="outgoing")
    target = relationship("TheoremNode", foreign_keys=[target_id], back_populates="incoming")


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"

    id = Column(String, primary_key=True, default=_uid)
    benchmark_name = Column(String(128), nullable=False)   # minif2f|proofnet|custom
    total_problems = Column(Integer, default=0)
    proved = Column(Integer, default=0)
    failed = Column(Integer, default=0)
    timeout_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    avg_proof_time_ms = Column(Float, default=0.0)
    provers_used = Column(JSON)
    results = Column(JSON)
    created_at = Column(DateTime, default=_now)


class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(64), nullable=False)
    entity_type = Column(String(64))
    entity_id = Column(String)
    detail = Column(Text)
    timestamp = Column(DateTime, default=_now)
