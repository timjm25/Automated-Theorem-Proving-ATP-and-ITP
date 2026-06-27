from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from atlas.api.schemas import TheoremNodeRequest, TheoremEdgeRequest
from atlas.db.database import get_db
from atlas.db.models import TheoremNode, TheoremEdge
from atlas.knowledge.graph import KnowledgeGraph

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


def _graph(db: Session) -> KnowledgeGraph:
    return KnowledgeGraph(db=db)


@router.get("/nodes")
def list_nodes(
    domain: str | None = None,
    library: str | None = None,
    node_type: str | None = None,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(TheoremNode)
    if domain:
        query = query.filter(TheoremNode.domain == domain)
    if library:
        query = query.filter(TheoremNode.library == library)
    if node_type:
        query = query.filter(TheoremNode.node_type == node_type)
    if q:
        query = query.filter(
            TheoremNode.name.contains(q) | TheoremNode.statement.contains(q)
        )
    total = query.count()
    nodes = query.offset(offset).limit(limit).all()
    return {
        "total": total,
        "nodes": [_node_dict(n) for n in nodes],
    }


@router.post("/nodes")
def add_node(req: TheoremNodeRequest, db: Session = Depends(get_db)):
    g = _graph(db)
    nid = g.add_node(
        name=req.name,
        statement=req.statement,
        node_type=req.node_type,
        library=req.library,
        language=req.language,
        domain=req.domain,
        tags=req.tags,
    )
    return {"id": nid, "name": req.name}


@router.get("/nodes/{node_id}")
def get_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(TheoremNode).get(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return _node_dict(node)


@router.get("/nodes/{node_id}/neighborhood")
def get_neighborhood(node_id: str, depth: int = 2, db: Session = Depends(get_db)):
    g = _graph(db)
    return g.get_neighborhood(node_id, depth=depth)


@router.post("/edges")
def add_edge(req: TheoremEdgeRequest, db: Session = Depends(get_db)):
    g = _graph(db)
    g.add_edge(req.source_id, req.target_id, req.relation, req.weight)
    return {"status": "created"}


@router.get("/graph")
def full_graph(limit: int = 200, db: Session = Depends(get_db)):
    nodes = db.query(TheoremNode).limit(limit).all()
    edges = db.query(TheoremEdge).limit(limit * 2).all()
    return {
        "nodes": [_node_dict(n) for n in nodes],
        "edges": [
            {
                "id": e.id, "source": e.source_id, "target": e.target_id,
                "relation": e.relation, "weight": e.weight,
            }
            for e in edges
        ],
    }


@router.get("/search")
def search(q: str, limit: int = 20, db: Session = Depends(get_db)):
    g = _graph(db)
    return {"results": g.search(q, limit=limit)}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    g = _graph(db)
    return g.stats()


@router.get("/relations")
def relation_types():
    return {"relations": KnowledgeGraph().relation_types()}


def _node_dict(node: TheoremNode) -> dict:
    return {
        "id": node.id,
        "name": node.name,
        "statement": node.statement,
        "node_type": node.node_type,
        "library": node.library,
        "language": node.language,
        "domain": node.domain,
        "tags": node.tags or [],
        "uses_count": node.uses_count,
        "created_at": node.created_at.isoformat() if node.created_at else None,
    }
