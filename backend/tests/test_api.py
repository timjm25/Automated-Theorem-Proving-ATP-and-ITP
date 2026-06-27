"""Tests for REST API endpoints."""
from __future__ import annotations
import pytest


class TestSystemEndpoints:
    def test_root(self, client):
        r = client.get("/")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "Atlas"
        assert "version" in data

    def test_status(self, client):
        r = client.get("/api/v1/status")
        assert r.status_code == 200
        data = r.json()
        assert "total_proofs" in data
        assert "available_provers" in data
        assert "knowledge_nodes" in data

    def test_provers_list(self, client):
        r = client.get("/api/v1/provers")
        assert r.status_code == 200
        data = r.json()
        assert "provers" in data
        names = [p["name"] for p in data["provers"]]
        assert "z3" in names


class TestProofEndpoints:
    def test_submit_proof_nl(self, client):
        r = client.post("/api/v1/proofs", json={"theorem": "1 + 1 = 2", "language": "nl"})
        assert r.status_code == 200
        data = r.json()
        assert data["status"] in ("proved", "failed", "counterexample")
        assert "proof_id" in data
        assert "agents_trace" in data

    def test_submit_proof_smt2_commutativity(self, client):
        smt = "(declare-const x Int)(declare-const y Int)(assert (not (= (+ x y) (+ y x))))(check-sat)"
        r = client.post("/api/v1/proofs", json={"theorem": smt, "language": "smt2"})
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "proved"

    def test_submit_proof_smt2_unsat_contradiction(self, client):
        smt = "(declare-const x Int)(assert (and (> x 0) (< x 0)))(check-sat)"
        r = client.post("/api/v1/proofs", json={"theorem": smt, "language": "smt2"})
        assert r.status_code == 200
        assert r.json()["status"] == "proved"

    def test_list_proofs(self, client):
        r = client.get("/api/v1/proofs")
        assert r.status_code == 200
        data = r.json()
        assert "proofs" in data
        assert "total" in data

    def test_get_proof_by_id(self, client):
        submit = client.post("/api/v1/proofs", json={"theorem": "∀ n, n = n"})
        proof_id = submit.json()["proof_id"]
        r = client.get(f"/api/v1/proofs/{proof_id}")
        assert r.status_code == 200
        assert r.json()["id"] == proof_id

    def test_get_proof_not_found(self, client):
        r = client.get("/api/v1/proofs/nonexistent-id-xyz")
        assert r.status_code == 404

    def test_proof_has_domain(self, client):
        r = client.post("/api/v1/proofs", json={
            "theorem": "∀ n m : ℕ, n + m = m + n", "language": "lean4"
        })
        data = r.json()
        assert "domain" in data

    def test_proof_response_has_confidence(self, client):
        r = client.post("/api/v1/proofs", json={"theorem": "test theorem", "language": "nl"})
        data = r.json()
        assert "confidence" in data
        assert 0.0 <= data["confidence"] <= 1.0

    def test_proof_with_timeout(self, client):
        r = client.post("/api/v1/proofs", json={
            "theorem": "P ∨ ¬P", "language": "nl", "timeout": 10
        })
        assert r.status_code == 200


class TestKnowledgeEndpoints:
    def test_list_nodes(self, client):
        r = client.get("/api/v1/knowledge/nodes")
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data
        assert "total" in data

    def test_knowledge_seeded(self, client):
        r = client.get("/api/v1/knowledge/nodes")
        data = r.json()
        assert data["total"] >= 10

    def test_add_node(self, client):
        r = client.post("/api/v1/knowledge/nodes", json={
            "name": "test_theorem_xyz",
            "statement": "∀ n : ℕ, n ≥ 0",
            "node_type": "theorem",
            "library": "user",
            "language": "lean4",
            "domain": "number_theory",
            "tags": ["natural_numbers"],
        })
        assert r.status_code == 200
        assert "id" in r.json()

    def test_filter_by_domain(self, client):
        r = client.get("/api/v1/knowledge/nodes?domain=number_theory")
        assert r.status_code == 200
        data = r.json()
        for node in data["nodes"]:
            assert node["domain"] == "number_theory"

    def test_search_nodes(self, client):
        r = client.get("/api/v1/knowledge/search?q=comm")
        assert r.status_code == 200
        assert "results" in r.json()

    def test_knowledge_stats(self, client):
        r = client.get("/api/v1/knowledge/stats")
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data
        assert "edges" in data

    def test_full_graph(self, client):
        r = client.get("/api/v1/knowledge/graph")
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data
        assert "edges" in data

    def test_relation_types(self, client):
        r = client.get("/api/v1/knowledge/relations")
        assert r.status_code == 200
        data = r.json()
        assert "depends-on" in data["relations"]

    def test_get_node_not_found(self, client):
        r = client.get("/api/v1/knowledge/nodes/nonexistent-xyz")
        assert r.status_code == 404


class TestBenchmarkEndpoints:
    def test_list_benchmarks(self, client):
        r = client.get("/api/v1/benchmarks")
        assert r.status_code == 200
        data = r.json()
        assert "available_benchmarks" in data
        assert "smt_arithmetic" in data["available_benchmarks"]

    def test_run_benchmark(self, client):
        r = client.post("/api/v1/benchmarks/run", json={
            "benchmark_name": "smt_arithmetic",
            "max_problems": 2,
        })
        assert r.status_code == 200
        data = r.json()
        assert "total" in data
        assert "proved" in data
        assert "success_rate" in data
        assert "run_id" in data

    def test_benchmark_results_stored(self, client):
        r = client.post("/api/v1/benchmarks/run", json={
            "benchmark_name": "propositional",
            "max_problems": 1,
        })
        run_id = r.json()["run_id"]
        r2 = client.get(f"/api/v1/benchmarks/{run_id}")
        assert r2.status_code == 200
        assert r2.json()["id"] == run_id
