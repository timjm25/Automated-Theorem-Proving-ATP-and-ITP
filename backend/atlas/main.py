"""Atlas FastAPI application factory."""
from __future__ import annotations
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from atlas.config import settings
from atlas.db.database import get_db, init_db
from atlas.api.schemas import SystemStatus, ProverStatus
from atlas.api.routes import proofs, knowledge, benchmarks, ws
from atlas.provers.registry import list_provers
from atlas.db.models import Proof, TheoremNode, TheoremEdge, BenchmarkRun


def create_app() -> FastAPI:
    app = FastAPI(
        title="Atlas — Neuro-Symbolic Theorem Proving Platform",
        description=(
            "AI-assisted ATP+ITP platform integrating Lean 4, Rocq, Isabelle, Z3, Vampire, "
            "and LLM planning. Every proof is machine-verified by a formal proof assistant."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(proofs.router)
    app.include_router(knowledge.router)
    app.include_router(benchmarks.router)
    app.include_router(ws.router)

    @app.on_event("startup")
    async def startup():
        init_db()
        # Seed knowledge graph on first run
        from atlas.db.database import SessionLocal
        from atlas.knowledge.graph import KnowledgeGraph
        from atlas.knowledge.seed import seed_knowledge_graph
        db = SessionLocal()
        try:
            if db.query(TheoremNode).count() == 0:
                g = KnowledgeGraph(db=db)
                seed_knowledge_graph(g)
        finally:
            db.close()

    @app.get("/", tags=["system"])
    def root():
        return {
            "name": "Atlas",
            "tagline": "Neuro-Symbolic Automated & Interactive Theorem Proving Platform",
            "version": "1.0.0",
            "docs": "/docs",
            "status": "operational",
        }

    @app.get("/api/v1/status", response_model=SystemStatus, tags=["system"])
    def status(db: Session = Depends(get_db)):
        proved = db.query(Proof).filter(Proof.status == "proved").count()
        failed = db.query(Proof).filter(Proof.status.in_(["failed", "timeout"])).count()
        return SystemStatus(
            version="1.0.0",
            total_proofs=db.query(Proof).count(),
            proved_count=proved,
            failed_count=failed,
            knowledge_nodes=db.query(TheoremNode).count(),
            knowledge_edges=db.query(TheoremEdge).count(),
            available_provers=[
                ProverStatus(**p) for p in list_provers()
            ],
            benchmark_runs=db.query(BenchmarkRun).count(),
        )

    @app.get("/api/v1/provers", tags=["system"])
    def list_all_provers():
        return {"provers": list_provers()}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("atlas.main:app", host="0.0.0.0", port=8000, reload=True)
