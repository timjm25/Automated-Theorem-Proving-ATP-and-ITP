from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from atlas.api.schemas import BenchmarkRequest
from atlas.agents.benchmarking import BenchmarkingAgent, list_benchmarks
from atlas.db.database import get_db
from atlas.db.models import BenchmarkRun, AuditLog

router = APIRouter(prefix="/api/v1/benchmarks", tags=["benchmarks"])


@router.get("")
def list_benchmark_runs(limit: int = 20, db: Session = Depends(get_db)):
    runs = db.query(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).limit(limit).all()
    return {
        "runs": [_run_dict(r) for r in runs],
        "available_benchmarks": list_benchmarks(),
    }


@router.post("/run")
async def run_benchmark(req: BenchmarkRequest, db: Session = Depends(get_db)):
    agent = BenchmarkingAgent()
    result = await agent.run({
        "benchmark_name": req.benchmark_name,
        "max_problems": req.max_problems,
    })
    output = result.output

    run = BenchmarkRun(
        benchmark_name=output.get("benchmark", req.benchmark_name),
        total_problems=output.get("total", 0),
        proved=output.get("proved", 0),
        failed=output.get("failed", 0),
        timeout_count=output.get("timeout", 0),
        success_rate=output.get("success_rate", 0.0),
        avg_proof_time_ms=output.get("avg_time_ms", 0.0),
        provers_used=["z3"],
        results=output.get("results", []),
    )
    db.add(run)
    db.add(AuditLog(
        action="benchmark_run",
        entity_type="benchmark",
        entity_id=run.id,
        detail=f"success_rate={output.get('success_rate')}%",
    ))
    db.commit()

    return {"run_id": run.id, **output}


@router.get("/{run_id}")
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(BenchmarkRun).get(run_id)
    if not run:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return _run_dict(run, include_results=True)


def _run_dict(r: BenchmarkRun, include_results: bool = False) -> dict:
    d = {
        "id": r.id,
        "benchmark_name": r.benchmark_name,
        "total_problems": r.total_problems,
        "proved": r.proved,
        "failed": r.failed,
        "timeout_count": r.timeout_count,
        "success_rate": r.success_rate,
        "avg_proof_time_ms": r.avg_proof_time_ms,
        "provers_used": r.provers_used or [],
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
    if include_results:
        d["results"] = r.results or []
    return d
