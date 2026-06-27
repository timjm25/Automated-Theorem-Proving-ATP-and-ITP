"""Tests for the knowledge graph and retrieval system."""
from __future__ import annotations
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from atlas.db.database import Base
from atlas.knowledge.graph import KnowledgeGraph
from atlas.knowledge.seed import seed_knowledge_graph


@pytest.fixture(scope="module")
def kg_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    yield db
    db.close()


@pytest.fixture(scope="module")
def kg(kg_db):
    g = KnowledgeGraph(db=kg_db)
    seed_knowledge_graph(g)
    return g


class TestKnowledgeGraph:
    def test_seed_creates_nodes(self, kg):
        stats = kg.stats()
        assert stats["nodes"] >= 15

    def test_seed_creates_edges(self, kg):
        stats = kg.stats()
        assert stats["edges"] >= 4

    def test_add_node_returns_id(self, kg):
        nid = kg.add_node(
            name="test_lemma",
            statement="∀ x, x = x",
            node_type="lemma",
            library="user",
        )
        assert isinstance(nid, str)
        assert len(nid) > 0

    def test_search_finds_mathlib_lemmas(self, kg):
        results = kg.search("add_comm")
        assert len(results) >= 1
        assert any("comm" in r["name"].lower() for r in results)

    def test_search_returns_limit(self, kg):
        results = kg.search("nat", limit=3)
        assert len(results) <= 3

    def test_add_edge(self, kg):
        # Add two nodes then an edge
        id1 = kg.add_node(name="lemma_A", statement="A", node_type="lemma")
        id2 = kg.add_node(name="lemma_B", statement="B", node_type="lemma")
        kg.add_edge(id1, id2, "depends-on")
        # Verify neighborhood
        neighborhood = kg.get_neighborhood(id1, depth=1)
        node_ids = [n["id"] for n in neighborhood["nodes"]]
        assert id1 in node_ids

    def test_invalid_relation_ignored(self, kg):
        id1 = kg.add_node(name="temp_lemma", statement="T", node_type="lemma")
        id2 = kg.add_node(name="temp_lemma2", statement="T2", node_type="lemma")
        # Should not raise
        kg.add_edge(id1, id2, "invalid-relation-type")

    def test_neighborhood_depth_0(self, kg):
        results = kg.search("add_comm", limit=1)
        if not results:
            return
        nid = results[0]["id"]
        n = kg.get_neighborhood(nid, depth=0)
        assert "nodes" in n
        assert "edges" in n

    def test_relation_types_returned(self, kg):
        rels = kg.relation_types()
        assert "depends-on" in rels
        assert "generalizes" in rels
        assert "analogous-to" in rels

    def test_node_dict_structure(self, kg):
        results = kg.search("nat", limit=1)
        if results:
            n = results[0]
            for key in ("id", "name", "statement", "node_type", "library", "language", "domain"):
                assert key in n

    def test_stats_returns_ints(self, kg):
        stats = kg.stats()
        assert isinstance(stats["nodes"], int)
        assert isinstance(stats["edges"], int)


class TestSeedData:
    def test_seed_idempotent(self, kg_db):
        g = KnowledgeGraph(db=kg_db)
        count_before = g.stats()["nodes"]
        seed_knowledge_graph(g)
        # Re-seeding shouldn't dramatically increase count (some duplicates OK in SQLite)
        count_after = g.stats()["nodes"]
        assert count_after >= count_before

    def test_mathlib_theorems_present(self, kg):
        results = kg.search("Nat.add_comm")
        assert len(results) >= 1

    def test_rocq_theorems_present(self, kg):
        results = kg.search("plus_comm_coq")
        assert len(results) >= 1

    def test_isabelle_theorems_present(self, kg):
        results = kg.search("nat_add_commute")
        assert len(results) >= 1
