"""Strategy Planner Agent — generates and ranks candidate proof strategies."""
from __future__ import annotations
from typing import Any
from atlas.agents.base import BaseAgent


_STRATEGY_CATALOG = [
    {
        "name": "induction",
        "description": "Mathematical induction on natural numbers or recursive structures",
        "applicable_domains": ["number_theory", "algebra", "combinatorics"],
        "prover_hints": {"lean4": "induction n", "coq": "induction n.", "isabelle": "by (induct n)"},
        "complexity_weight": 0.7,
    },
    {
        "name": "smt_discharge",
        "description": "Hand to SMT solver (Z3/CVC5) for arithmetic / propositional reasoning",
        "applicable_domains": ["logic", "number_theory", "algebra"],
        "prover_hints": {"lean4": "omega", "coq": "lia.", "isabelle": "by arith"},
        "complexity_weight": 0.2,
    },
    {
        "name": "contradiction",
        "description": "Assume negation and derive a contradiction (proof by refutation)",
        "applicable_domains": ["logic", "number_theory", "general"],
        "prover_hints": {"lean4": "by_contradiction h", "coq": "exfalso.", "isabelle": "by contradiction"},
        "complexity_weight": 0.4,
    },
    {
        "name": "rewriting",
        "description": "Apply equational rewriting and simplification lemmas",
        "applicable_domains": ["algebra", "logic", "general"],
        "prover_hints": {"lean4": "simp [*]", "coq": "rewrite H.", "isabelle": "by (simp add: *)"},
        "complexity_weight": 0.3,
    },
    {
        "name": "case_analysis",
        "description": "Split the proof into finitely many cases",
        "applicable_domains": ["logic", "combinatorics", "general"],
        "prover_hints": {"lean4": "rcases h with ⟨_, _⟩", "coq": "destruct H.", "isabelle": "by cases"},
        "complexity_weight": 0.5,
    },
    {
        "name": "algebraic_manipulation",
        "description": "Ring/field arithmetic normalization",
        "applicable_domains": ["algebra"],
        "prover_hints": {"lean4": "ring", "coq": "ring.", "isabelle": "by ring"},
        "complexity_weight": 0.2,
    },
    {
        "name": "existential_witness",
        "description": "Provide a concrete witness for an existential goal",
        "applicable_domains": ["logic", "number_theory"],
        "prover_hints": {"lean4": "exact ⟨w, hw⟩", "coq": "exact ⟨w, hw⟩.", "isabelle": "by (intro w)"},
        "complexity_weight": 0.3,
    },
    {
        "name": "category_theoretic",
        "description": "Use functoriality, natural transformations, or universal properties",
        "applicable_domains": ["category_theory", "algebra"],
        "prover_hints": {"lean4": "exact Functor.comp_id _", "coq": "apply functor_id.", "isabelle": "—"},
        "complexity_weight": 0.9,
    },
    {
        "name": "sledgehammer",
        "description": "Isabelle/HOL Sledgehammer automated external prover call",
        "applicable_domains": ["general"],
        "prover_hints": {"isabelle": "by sledgehammer"},
        "complexity_weight": 0.5,
    },
    {
        "name": "decide",
        "description": "Fully decidable propositional / finite check",
        "applicable_domains": ["logic", "combinatorics"],
        "prover_hints": {"lean4": "decide", "coq": "decide.", "isabelle": "by decide"},
        "complexity_weight": 0.1,
    },
]


class StrategyPlannerAgent(BaseAgent):
    def __init__(self):
        super().__init__("strategy_planner", timeout=5.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        domain = context.get("domain", "general")
        language = context.get("language", "auto")
        suggested = context.get("suggested_strategies", [])
        complexity = context.get("complexity_estimate", "medium")
        has_quantifiers = context.get("has_quantifiers", False)
        has_induction = context.get("has_induction", False)

        ranked = self._rank_strategies(domain, language, suggested, complexity,
                                       has_quantifiers, has_induction)
        plan = self._build_plan(ranked, language)

        return {
            "ranked_strategies": ranked,
            "plan": plan,
            "primary_strategy": ranked[0]["name"] if ranked else "simplification",
            "estimated_steps": self._estimate_steps(ranked, complexity),
            "parallel_atp": complexity in ("trivial", "easy"),
        }

    def _rank_strategies(
        self, domain: str, language: str,
        suggested: list[str], complexity: str,
        has_quantifiers: bool, has_induction: bool,
    ) -> list[dict]:
        scores: list[tuple[float, dict]] = []

        for strat in _STRATEGY_CATALOG:
            score = 0.0

            # Boost if explicitly suggested by Problem Understanding Agent
            if strat["name"] in suggested:
                score += 3.0

            # Boost if domain matches
            if domain in strat["applicable_domains"] or "general" in strat["applicable_domains"]:
                score += 2.0

            # Boost fast strategies for simple problems
            if complexity in ("trivial", "easy") and strat["complexity_weight"] < 0.3:
                score += 2.0

            # Boost induction for inductive problems
            if has_induction and strat["name"] == "induction":
                score += 3.0

            # Boost SMT for quantifier-free
            if not has_quantifiers and strat["name"] == "smt_discharge":
                score += 1.5

            # Penalize heavy strategies for trivial problems
            if complexity == "trivial" and strat["complexity_weight"] > 0.7:
                score -= 2.0

            scores.append((score, strat))

        scores.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scores[:6]]

    def _build_plan(self, ranked: list[dict], language: str) -> list[str]:
        plan = []
        for i, strat in enumerate(ranked[:3], 1):
            hint = strat["prover_hints"].get(language, strat["prover_hints"].get("lean4", "auto"))
            plan.append(f"Step {i}: Try {strat['name']} ({hint})")
        plan.append("Step N: Verify with Z3 / native prover")
        return plan

    def _estimate_steps(self, ranked: list[dict], complexity: str) -> int:
        base = {"trivial": 1, "easy": 3, "medium": 8, "hard": 20}.get(complexity, 5)
        if ranked and ranked[0]["name"] == "smt_discharge":
            return max(1, base // 2)
        return base
