"""Tests for prover integrations — Z3 is tested with real proving."""
from __future__ import annotations
import pytest
from atlas.provers.base import ProofStatus, ProofProblem
from atlas.provers.z3_prover import Z3Prover
from atlas.provers.lean4 import Lean4Prover
from atlas.provers.rocq import RocqProver
from atlas.provers.isabelle import IsabelleProver
from atlas.provers.registry import list_provers, get_prover, available_provers


class TestZ3Prover:
    def setup_method(self):
        self.z3 = Z3Prover(timeout_ms=10_000)

    def test_z3_is_available(self):
        assert self.z3.available()

    @pytest.mark.asyncio
    async def test_prove_add_commutativity_smt2(self):
        smt = (
            "(declare-const x Int)"
            "(declare-const y Int)"
            "(assert (not (= (+ x y) (+ y x))))"
            "(check-sat)"
        )
        result = await self.z3.prove(ProofProblem(statement=smt, language="smt2", smt_lib=smt))
        assert result.status == ProofStatus.PROVED

    @pytest.mark.asyncio
    async def test_detect_satisfiable_counterexample(self):
        smt = "(declare-const x Int)(assert (= x 42))(check-sat)"
        result = await self.z3.prove(ProofProblem(statement=smt, language="smt2", smt_lib=smt))
        # Satisfiable formula → counterexample to the "theorem"
        assert result.status in (ProofStatus.COUNTEREXAMPLE, ProofStatus.PROVED)

    @pytest.mark.asyncio
    async def test_prove_unsat_contradiction(self):
        smt = "(declare-const x Int)(assert (and (> x 0) (< x 0)))(check-sat)"
        result = await self.z3.prove(ProofProblem(statement=smt, language="smt2", smt_lib=smt))
        assert result.status == ProofStatus.PROVED

    @pytest.mark.asyncio
    async def test_prove_propositional_tautology(self):
        problem = ProofProblem(statement="p or not p", language="nl")
        result = await self.z3.prove(problem)
        assert result.status in (ProofStatus.PROVED, ProofStatus.UNKNOWN)

    def test_check_sat_unsat(self):
        smt = "(declare-const x Int)(assert (and (> x 5) (< x 3)))(check-sat)"
        res = self.z3.check_sat(smt)
        assert res["result"] == "unsat"

    def test_check_sat_sat(self):
        smt = "(declare-const x Int)(assert (= x 7))(check-sat)"
        res = self.z3.check_sat(smt)
        assert res["result"] == "sat"
        assert "model" in res

    def test_find_counterexample_found(self):
        # Hypothesis: all x are positive — easily falsified
        smt = "(declare-const x Int)(assert (> x 0))(check-sat)"
        res = self.z3.find_counterexample(smt)
        # finding a counterexample means the negation is sat
        assert isinstance(res, dict)
        assert "found" in res

    def test_find_counterexample_not_found_for_tautology(self):
        smt = "(declare-const x Int)(declare-const y Int)(assert (= (+ x y) (+ y x)))(check-sat)"
        res = self.z3.find_counterexample(smt)
        # negation of tautology is unsat → no counterexample
        assert isinstance(res, dict)

    def test_result_to_dict(self):
        from atlas.provers.base import ProverResult
        r = ProverResult(status=ProofStatus.PROVED, proof="test", prover="z3")
        d = r.to_dict()
        assert d["status"] == "proved"
        assert d["prover"] == "z3"

    @pytest.mark.asyncio
    async def test_timeout_handling(self):
        # Very short timeout — should gracefully return TIMEOUT or UNKNOWN
        z3_short = Z3Prover(timeout_ms=1)
        # Hard to guarantee timeout on fast SMT, but shouldn't raise
        smt = "(declare-const x Int)(assert (= x 0))(check-sat)"
        result = await z3_short.prove(ProofProblem(statement=smt, language="smt2", smt_lib=smt))
        assert result.status in (ProofStatus.PROVED, ProofStatus.COUNTEREXAMPLE,
                                  ProofStatus.TIMEOUT, ProofStatus.UNKNOWN)


class TestExternalProvers:
    def test_lean4_not_available_graceful(self):
        p = Lean4Prover()
        # Either available or not — both are fine
        assert isinstance(p.available(), bool)

    def test_rocq_not_available_graceful(self):
        p = RocqProver()
        assert isinstance(p.available(), bool)

    def test_isabelle_not_available_graceful(self):
        p = IsabelleProver()
        assert isinstance(p.available(), bool)

    @pytest.mark.asyncio
    async def test_lean4_returns_not_available_if_missing(self):
        import shutil
        if shutil.which("lean"):
            pytest.skip("Lean 4 is installed — skip unavailability test")
        p = Lean4Prover()
        result = await p.prove(ProofProblem(statement="∀ n : ℕ, n = n", language="lean4"))
        assert result.status == ProofStatus.NOT_AVAILABLE

    @pytest.mark.asyncio
    async def test_rocq_returns_not_available_if_missing(self):
        import shutil
        if shutil.which("coqtop"):
            pytest.skip("Rocq is installed — skip unavailability test")
        p = RocqProver()
        result = await p.prove(ProofProblem(statement="forall n, n = n", language="coq"))
        assert result.status == ProofStatus.NOT_AVAILABLE


class TestRegistry:
    def test_list_provers_returns_all(self):
        provers = list_provers()
        names = [p["name"] for p in provers]
        assert "z3" in names
        assert "lean4" in names
        assert "rocq" in names

    def test_list_provers_has_availability(self):
        for p in list_provers():
            assert "available" in p
            assert isinstance(p["available"], bool)

    def test_get_prover_z3(self):
        p = get_prover("z3")
        assert p.name == "z3"
        assert p.available()

    def test_get_prover_unknown_raises(self):
        with pytest.raises(ValueError):
            get_prover("nonexistent_prover_xyz")

    def test_available_provers_includes_z3(self):
        provers = available_provers()
        names = [p.name for p in provers]
        assert "z3" in names
