"""Mathematical Knowledge Graph — nodes are theorems/lemmas/definitions, edges are relationships."""
from __future__ import annotations
from typing import Any


_RELATION_TYPES = [
    "depends-on",
    "generalizes",
    "specializes",
    "rewrites",
    "analogous-to",
    "used-with",
    "contradicts",
]


class KnowledgeGraph:
    def __init__(self, db=None):
        self._db = db

    def add_node(
        self, name: str, statement: str, node_type: str = "theorem",
        library: str = "user", language: str = "lean4", domain: str = "general",
        tags: list[str] | None = None,
    ) -> str:
        """Insert a theorem node and return its ID."""
        if self._db is None:
            return ""
        from atlas.db.models import TheoremNode
        import uuid
        node = TheoremNode(
            id=str(uuid.uuid4()),
            name=name,
            statement=statement,
            node_type=node_type,
            library=library,
            language=language,
            domain=domain,
            tags=tags or [],
        )
        self._db.add(node)
        self._db.commit()
        return node.id

    def add_edge(self, source_id: str, target_id: str, relation: str, weight: float = 1.0) -> None:
        if self._db is None or relation not in _RELATION_TYPES:
            return
        from atlas.db.models import TheoremEdge
        import uuid
        edge = TheoremEdge(
            id=str(uuid.uuid4()),
            source_id=source_id,
            target_id=target_id,
            relation=relation,
            weight=weight,
        )
        self._db.add(edge)
        self._db.commit()

    def get_neighborhood(self, node_id: str, depth: int = 2) -> dict[str, Any]:
        """Return a subgraph within `depth` hops from `node_id`."""
        if self._db is None:
            return {"nodes": [], "edges": []}

        from atlas.db.models import TheoremNode, TheoremEdge

        visited_ids: set[str] = set()
        frontier = {node_id}
        all_nodes: list[dict] = []
        all_edges: list[dict] = []

        for _ in range(depth):
            if not frontier:
                break
            next_frontier: set[str] = set()
            for nid in frontier:
                if nid in visited_ids:
                    continue
                visited_ids.add(nid)
                node = self._db.query(TheoremNode).get(nid)
                if node:
                    all_nodes.append(self._node_to_dict(node))
                edges = self._db.query(TheoremEdge).filter(
                    (TheoremEdge.source_id == nid) | (TheoremEdge.target_id == nid)
                ).all()
                for e in edges:
                    all_edges.append({
                        "source": e.source_id, "target": e.target_id,
                        "relation": e.relation, "weight": e.weight,
                    })
                    next_frontier.add(e.target_id if e.source_id == nid else e.source_id)
            frontier = next_frontier - visited_ids

        return {"nodes": all_nodes, "edges": all_edges}

    def search(self, query: str, limit: int = 10) -> list[dict]:
        if self._db is None:
            return []
        from atlas.db.models import TheoremNode
        nodes = self._db.query(TheoremNode).filter(
            TheoremNode.name.contains(query) | TheoremNode.statement.contains(query)
        ).limit(limit).all()
        return [self._node_to_dict(n) for n in nodes]

    def stats(self) -> dict[str, int]:
        if self._db is None:
            return {"nodes": 0, "edges": 0}
        from atlas.db.models import TheoremNode, TheoremEdge
        return {
            "nodes": self._db.query(TheoremNode).count(),
            "edges": self._db.query(TheoremEdge).count(),
        }

    def _node_to_dict(self, node) -> dict:
        return {
            "id": node.id,
            "name": node.name,
            "statement": node.statement[:200],
            "node_type": node.node_type,
            "library": node.library,
            "language": node.language,
            "domain": node.domain,
            "tags": node.tags or [],
            "uses_count": node.uses_count,
        }

    def relation_types(self) -> list[str]:
        return _RELATION_TYPES
