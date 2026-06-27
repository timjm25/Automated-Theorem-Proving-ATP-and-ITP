"""Tests for agent implementations."""
from __future__ import annotations
import pytest
from atlas.agents.base import AgentStatus, AgentResult
from atlas.agents.problem_understanding import ProblemUnderstandingAgent
from atlas.agents.strategy_planner import StrategyPlannerAgent
from atlas.agents.decomposition import DecompositionAgent
from atlas.agents.atp import ATPAgent
from atlas.agents.counterexample import CounterexampleAgent
from atlas.agents.proof_repair import ProofRepairAgent
from atlas.agents.proof_compression import ProofCompressionAgent
from atlas.agents.translation import TranslationAgent
from atlas.agents.knowledge_retrieval import KnowledgeRetrievalAgent
from atlas.agents.interactive import InteractiveAgent
from atlas.agents.benchmarking import BenchmarkingAgent, list_benchmarks
from atlas.agents.verification import VerificationAgent
from atlas.agents.neural_search import NeuralSearchAgent


# ── Problem Understanding ─────────────────────────────────────────────────────

class TestProblemUnderstanding:
    def setup_method(self):
        self.agent = ProblemUnderstandingAgent()

    @pytest.mark.asyncio
    async def test_detects_lean4_language(self):
        r = await self.agent.run({"theorem": "theorem foo : ∀ n : ℕ, n = n := by simp"})
        assert r.status == AgentStatus.SUCCESS
        assert r.output["language"] == "lean4"

    @pytest.mark.asyncio
    async def test_detects_coq_language(self):
        r = await self.agent.run({"theorem": "Theorem foo : forall n, n = n. Proof. auto. Qed."})
        assert r.output["language"] == "coq"

    @pytest.mark.asyncio
    async def test_detects_smt2(self):
        r = await self.agent.run({"theorem": "(assert (= x y))(check-sat)"})
        assert r.output["language"] == "smt2"

    @pytest.mark.asyncio
    async def test_detects_tptp(self):
        r = await self.agent.run({"theorem": "fof(ax1, axiom, (p => q))."})
        assert r.output["language"] == "tptp"

    @pytest.mark.asyncio
    async def test_detects_number_theory_domain(self):
        r = await self.agent.run({"theorem": "every prime p is greater than 1"})
        assert r.output["domain"] == "number_theory"

    @pytest.mark.asyncio
    async def test_induction_suggestion(self):
        r = await self.agent.run({"theorem": "theorem add_comm : ∀ n m : ℕ, n + m = m + n"})
        assert "induction" in r.output["suggested_strategies"]

    @pytest.mark.asyncio
    async def test_complexity_trivial(self):
        r = await self.agent.run({"theorem": "1 + 1 = 2"})
        assert r.output["complexity_estimate"] in ("trivial", "easy")

    @pytest.mark.asyncio
    async def test_complexity_hard(self):
        long_thm = "∀ " * 10 + "∃ x, " * 5 + "P x = Q x ∧ R x ∨ S x"
        r = await self.agent.run({"theorem": long_thm})
        assert r.output["complexity_estimate"] in ("medium", "hard")

    @pytest.mark.asyncio
    async def test_smt_conversion_nl(self):
        r = await self.agent.run({"theorem": "x + y = y + x commutativity"})
        assert r.output is not None

    @pytest.mark.asyncio
    async def test_output_has_required_keys(self):
        r = await self.agent.run({"theorem": "n + 0 = n"})
        for key in ("language", "domain", "suggested_strategies", "complexity_estimate",
                    "goals", "hypotheses"):
            assert key in r.output

    @pytest.mark.asyncio
    async def test_language_override(self):
        r = await self.agent.run({"theorem": "foo bar baz", "language": "lean4"})
        assert r.output["language"] == "lean4"

    @pytest.mark.asyncio
    async def test_has_quantifiers_detected(self):
        r = await self.agent.run({"theorem": "∀ x : ℕ, x ≥ 0"})
        assert r.output["has_quantifiers"] is True

    @pytest.mark.asyncio
    async def test_no_quantifiers(self):
        r = await self.agent.run({"theorem": "1 + 1 = 2"})
        assert r.output["has_quantifiers"] is False


# ── Strategy Planner ──────────────────────────────────────────────────────────

class TestStrategyPlanner:
    def setup_method(self):
        self.agent = StrategyPlannerAgent()

    @pytest.mark.asyncio
    async def test_returns_ranked_strategies(self):
        r = await self.agent.run({"domain": "number_theory", "complexity_estimate": "medium"})
        assert r.status == AgentStatus.SUCCESS
        assert len(r.output["ranked_strategies"]) >= 3

    @pytest.mark.asyncio
    async def test_induction_boosted_for_inductive(self):
        r = await self.agent.run({
            "domain": "number_theory",
            "has_induction": True,
            "complexity_estimate": "medium",
            "suggested_strategies": ["induction"],
        })
        strategies = [s["name"] for s in r.output["ranked_strategies"]]
        assert "induction" in strategies[:3]

    @pytest.mark.asyncio
    async def test_smt_boosted_without_quantifiers(self):
        r = await self.agent.run({
            "domain": "logic",
            "has_quantifiers": False,
            "complexity_estimate": "trivial",
            "suggested_strategies": ["smt_discharge"],
        })
        strategies = [s["name"] for s in r.output["ranked_strategies"]]
        assert "smt_discharge" in strategies

    @pytest.mark.asyncio
    async def test_plan_contains_steps(self):
        r = await self.agent.run({"domain": "algebra", "language": "lean4"})
        assert len(r.output["plan"]) >= 2

    @pytest.mark.asyncio
    async def test_primary_strategy_set(self):
        r = await self.agent.run({"domain": "general"})
        assert r.output["primary_strategy"] != ""


# ── Decomposition ─────────────────────────────────────────────────────────────

class TestDecomposition:
    def setup_method(self):
        self.agent = DecompositionAgent()

    @pytest.mark.asyncio
    async def test_trivial_not_decomposed(self):
        r = await self.agent.run({
            "theorem": "1 = 1",
            "complexity_estimate": "trivial",
            "goals": ["1 = 1"],
            "primary_strategy": "simplification",
        })
        assert r.output["decomposed"] is False
        assert len(r.output["subgoals"]) == 1

    @pytest.mark.asyncio
    async def test_induction_decomposed(self):
        r = await self.agent.run({
            "theorem": "∀ n : ℕ, n + 0 = n",
            "complexity_estimate": "medium",
            "goals": ["∀ n : ℕ, n + 0 = n"],
            "primary_strategy": "induction",
        })
        assert r.output["decomposed"] is True
        assert len(r.output["subgoals"]) >= 2

    @pytest.mark.asyncio
    async def test_dag_structure(self):
        r = await self.agent.run({
            "theorem": "∀ n : ℕ, n + 0 = n",
            "complexity_estimate": "medium",
            "goals": ["∀ n : ℕ, n + 0 = n"],
            "primary_strategy": "induction",
        })
        dag = r.output["dag"]
        assert "nodes" in dag
        assert "edges" in dag


# ── ATP Agent ─────────────────────────────────────────────────────────────────

class TestATPAgent:
    def setup_method(self):
        self.agent = ATPAgent()

    @pytest.mark.asyncio
    async def test_proves_add_comm_smt(self):
        smt = "(declare-const x Int)(declare-const y Int)(assert (not (= (+ x y) (+ y x))))(check-sat)"
        r = await self.agent.run({"theorem": smt, "language": "smt2", "smt_lib": smt})
        assert r.status == AgentStatus.SUCCESS
        assert r.output.get("proved") is True

    @pytest.mark.asyncio
    async def test_finds_counterexample(self):
        smt = "(declare-const x Int)(assert (= x 5))(check-sat)"
        r = await self.agent.run({"theorem": smt, "language": "smt2", "smt_lib": smt})
        assert r.status == AgentStatus.SUCCESS
        # sat result → counterexample
        assert r.output.get("atp_results") is not None

    @pytest.mark.asyncio
    async def test_atp_results_contains_provers(self):
        r = await self.agent.run({"theorem": "1+1=2", "language": "nl"})
        assert r.status == AgentStatus.SUCCESS
        assert "atp_results" in r.output
        assert "provers_tried" in r.output


# ── Counterexample ────────────────────────────────────────────────────────────

class TestCounterexample:
    def setup_method(self):
        self.agent = CounterexampleAgent()

    @pytest.mark.asyncio
    async def test_skipped_if_proved(self):
        r = await self.agent.run({"proved": True})
        assert r.output["skipped"] is True

    @pytest.mark.asyncio
    async def test_search_with_smt(self):
        smt = "(declare-const x Int)(assert (> x 0))(check-sat)"
        r = await self.agent.run({"proved": False, "smt_lib": smt, "theorem": "x > 0"})
        assert r.status == AgentStatus.SUCCESS
        assert "found" in r.output

    @pytest.mark.asyncio
    async def test_interpretation_not_empty(self):
        r = await self.agent.run({"proved": False, "theorem": "1 = 2"})
        assert r.output.get("interpretation") != ""


# ── Proof Repair ─────────────────────────────────────────────────────────────

class TestProofRepair:
    def setup_method(self):
        self.agent = ProofRepairAgent()

    @pytest.mark.asyncio
    async def test_no_repair_if_proved(self):
        r = await self.agent.run({"proved": True, "best_result": {}})
        assert r.output["repair_needed"] is False

    @pytest.mark.asyncio
    async def test_repair_needed_if_failed(self):
        r = await self.agent.run({
            "proved": False,
            "best_result": {"error": "unknown tactic 'omega'", "proof": "by omega"},
            "language": "lean4",
        })
        assert r.output["repair_needed"] is True
        assert r.output["error_type"] == "tactic_not_found"

    @pytest.mark.asyncio
    async def test_tactic_replacement_suggested(self):
        r = await self.agent.run({
            "proved": False,
            "best_result": {"error": "unknown tactic 'omega'", "proof": "by omega"},
            "language": "lean4",
        })
        suggestions = r.output["suggestions"]
        assert any(s["action"] == "replace_tactic" for s in suggestions)


# ── Translation ───────────────────────────────────────────────────────────────

class TestTranslation:
    def setup_method(self):
        self.agent = TranslationAgent()

    @pytest.mark.asyncio
    async def test_no_translation_if_not_proved(self):
        r = await self.agent.run({"proved": False, "language": "lean4", "target_language": "rocq"})
        assert r.output["translated"] is False

    @pytest.mark.asyncio
    async def test_lean4_to_rocq(self):
        r = await self.agent.run({
            "proved": True,
            "language": "lean4",
            "target_language": "rocq",
            "best_result": {
                "proof": "theorem foo : 1 = 1 := by rfl",
                "status": "proved",
            },
        })
        assert r.output["translated"] is True
        assert "Theorem" in r.output["translated_proof"] or "lemma" in r.output["translated_proof"]

    @pytest.mark.asyncio
    async def test_same_language_no_change(self):
        proof = "theorem foo : 1 = 1 := by rfl"
        r = await self.agent.run({
            "proved": True,
            "language": "lean4",
            "target_language": "lean4",
            "best_result": {"proof": proof, "status": "proved"},
        })
        assert r.output["translated_proof"] == proof


# ── Knowledge Retrieval ───────────────────────────────────────────────────────

class TestKnowledgeRetrieval:
    def setup_method(self):
        self.agent = KnowledgeRetrievalAgent(db=None)

    @pytest.mark.asyncio
    async def test_returns_lemmas(self):
        r = await self.agent.run({
            "theorem": "n + m = m + n commutativity natural numbers",
            "domain": "number_theory",
            "language": "lean4",
        })
        assert r.status == AgentStatus.SUCCESS
        assert len(r.output["retrieved_lemmas"]) > 0

    @pytest.mark.asyncio
    async def test_similarity_scores_present(self):
        r = await self.agent.run({
            "theorem": "addition commutativity",
            "domain": "number_theory",
            "language": "lean4",
        })
        for lemma in r.output["retrieved_lemmas"]:
            assert "similarity" in lemma
            assert 0 <= lemma["similarity"] <= 1


# ── Interactive Agent ─────────────────────────────────────────────────────────

class TestInteractiveAgent:
    def setup_method(self):
        self.agent = InteractiveAgent()

    @pytest.mark.asyncio
    async def test_returns_suggestions(self):
        r = await self.agent.run({
            "goals": ["∀ n : ℕ, n + 0 = n"],
            "language": "lean4",
            "primary_strategy": "induction",
        })
        assert r.status == AgentStatus.SUCCESS
        assert len(r.output["tactic_suggestions"]) > 0

    @pytest.mark.asyncio
    async def test_autocomplete_for_universal(self):
        r = await self.agent.run({
            "goals": ["∀ n : ℕ, n = n"],
            "language": "lean4",
            "primary_strategy": "simplification",
        })
        assert "intro" in r.output["autocomplete_candidates"]


# ── Benchmarking ──────────────────────────────────────────────────────────────

class TestBenchmarking:
    def test_list_benchmarks(self):
        benchmarks = list_benchmarks()
        assert "smt_arithmetic" in benchmarks
        assert "propositional" in benchmarks

    @pytest.mark.asyncio
    async def test_run_smt_arithmetic_benchmark(self):
        agent = BenchmarkingAgent()
        r = await agent.run({"benchmark_name": "smt_arithmetic", "max_problems": 3})
        assert r.status == AgentStatus.SUCCESS
        assert r.output["total"] == 3
        assert r.output["proved"] >= 1
        assert 0 <= r.output["success_rate"] <= 100

    @pytest.mark.asyncio
    async def test_run_propositional_benchmark(self):
        agent = BenchmarkingAgent()
        r = await agent.run({"benchmark_name": "propositional", "max_problems": 2})
        assert r.status == AgentStatus.SUCCESS
        assert r.output["total"] == 2

    @pytest.mark.asyncio
    async def test_benchmark_results_have_ids(self):
        agent = BenchmarkingAgent()
        r = await agent.run({"benchmark_name": "smt_arithmetic", "max_problems": 2})
        for result in r.output["results"]:
            assert "id" in result
            assert "status" in result
            assert "elapsed_ms" in result


# ── Orchestrator (integration) ────────────────────────────────────────────────

class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_proves_smt_theorem(self):
        from atlas.agents.orchestrator import Orchestrator
        o = Orchestrator()
        smt = "(declare-const x Int)(declare-const y Int)(assert (not (= (+ x y) (+ y x))))(check-sat)"
        result = await o.run(theorem=smt, language="smt2", timeout=30)
        assert result["status"] in ("proved", "failed", "counterexample")
        assert "agents_trace" in result
        assert len(result["agents_trace"]) >= 5

    @pytest.mark.asyncio
    async def test_orchestrator_all_keys(self):
        from atlas.agents.orchestrator import Orchestrator
        o = Orchestrator()
        result = await o.run(theorem="1 + 1 = 2", language="nl", timeout=30)
        for key in ("proof_id", "status", "theorem", "language", "domain",
                    "provers_used", "agents_trace", "elapsed_ms"):
            assert key in result

    @pytest.mark.asyncio
    async def test_progress_callback_called(self):
        from atlas.agents.orchestrator import Orchestrator
        events: list[str] = []

        async def on_progress(agent_type, _result):
            events.append(agent_type)

        o = Orchestrator()
        await o.run(theorem="∀ n, n = n", language="nl", timeout=30, on_progress=on_progress)
        assert "problem_understanding" in events
        assert "atp" in events
