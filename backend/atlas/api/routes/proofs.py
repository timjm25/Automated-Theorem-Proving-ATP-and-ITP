from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from atlas.api.schemas import ProofRequest, ProofResponse
from atlas.agents.orchestrator import Orchestrator
from atlas.db.database import get_db
from atlas.db.models import Proof, AuditLog

router = APIRouter(prefix="/api/v1/proofs", tags=["proofs"])


@router.post("", response_model=ProofResponse)
async def submit_proof(req: ProofRequest, db: Session = Depends(get_db)):
    """Submit a theorem for proof. Runs the full agent pipeline synchronously."""
    orchestrator = Orchestrator()
    result = await orchestrator.run(
        theorem=req.theorem,
        language=req.language,
        strategy=req.strategy,
        timeout=req.timeout,
        target_language=req.target_language,
        db=db,
    )

    proof = Proof(
        id=result["proof_id"],
        theorem=req.theorem,
        language=result["language"],
        strategy=req.strategy,
        status=result["status"],
        proof_text=result.get("proof_text"),
        proof_steps=result.get("proof_steps", []),
        counterexample=result.get("counterexample"),
        agents_trace=result.get("agents_trace", []),
        provers_used=result.get("provers_used", []),
        confidence=result.get("confidence", 0.0),
        elapsed_ms=result.get("elapsed_ms", 0.0),
    )
    db.add(proof)
    db.add(AuditLog(
        action="proof_submitted",
        entity_type="proof",
        entity_id=proof.id,
        detail=f"status={result['status']} prover={result.get('provers_used', [])}",
    ))
    db.commit()

    return ProofResponse(**{
        **result,
        "proof_text": result.get("proof_text"),
        "proof_steps": result.get("proof_steps", []),
        "counterexample": result.get("counterexample"),
        "agents_trace": result.get("agents_trace", []),
        "provers_used": result.get("provers_used", []),
        "retrieved_lemmas": result.get("retrieved_lemmas", []),
        "ranked_strategies": result.get("ranked_strategies", []),
        "tactic_suggestions": result.get("tactic_suggestions", []),
        "translated_proof": result.get("translated_proof"),
        "verification_method": result.get("verification_method", "n/a"),
    })


@router.get("")
def list_proofs(limit: int = 20, offset: int = 0, db: Session = Depends(get_db)):
    proofs = db.query(Proof).order_by(Proof.created_at.desc()).offset(offset).limit(limit).all()
    total = db.query(Proof).count()
    return {
        "total": total,
        "proofs": [_proof_summary(p) for p in proofs],
    }


@router.get("/{proof_id}")
def get_proof(proof_id: str, db: Session = Depends(get_db)):
    proof = db.query(Proof).get(proof_id)
    if not proof:
        raise HTTPException(status_code=404, detail="Proof not found")
    return {
        "id": proof.id,
        "theorem": proof.theorem,
        "language": proof.language,
        "status": proof.status,
        "proof_text": proof.proof_text,
        "proof_steps": proof.proof_steps or [],
        "counterexample": proof.counterexample,
        "agents_trace": proof.agents_trace or [],
        "provers_used": proof.provers_used or [],
        "confidence": proof.confidence,
        "elapsed_ms": proof.elapsed_ms,
        "created_at": proof.created_at.isoformat() if proof.created_at else None,
    }


def _proof_summary(p: Proof) -> dict:
    return {
        "id": p.id,
        "theorem": p.theorem[:100],
        "language": p.language,
        "status": p.status,
        "confidence": p.confidence,
        "elapsed_ms": p.elapsed_ms,
        "provers_used": p.provers_used or [],
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }
