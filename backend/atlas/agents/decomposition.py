"""Decomposition Agent — splits complex proofs into subgoals and helper lemmas."""
from __future__ import annotations
import re
from typing import Any
from atlas.agents.base import BaseAgent


class DecompositionAgent(BaseAgent):
    def __init__(self):
        super().__init__("decomposition", timeout=10.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        complexity = context.get("complexity_estimate", "medium")
        language = context.get("language", "lean4")
        goals = context.get("goals", [theorem])
        strategy = context.get("primary_strategy", "simplification")

        if complexity in ("trivial", "easy"):
            return {
                "subgoals": [{"id": "G0", "goal": goals[0], "depth": 0, "strategy": strategy}],
                "dag": {"nodes": ["G0"], "edges": []},
                "helper_lemmas": [],
                "decomposed": False,
            }

        subgoals = self._decompose(goals[0], strategy, language)
        helpers = self._identify_helpers(goals[0], language)
        dag = self._build_dag(subgoals)

        return {
            "subgoals": subgoals,
            "dag": dag,
            "helper_lemmas": helpers,
            "decomposed": len(subgoals) > 1,
        }

    def _decompose(self, goal: str, strategy: str, language: str) -> list[dict]:
        """Strategy-specific decomposition."""
        if strategy == "induction":
            return self._induction_decompose(goal, language)
        if strategy == "case_analysis":
            return self._case_decompose(goal, language)
        if strategy == "contradiction":
            return [
                {"id": "G0", "goal": f"Assume ¬({goal})", "depth": 0, "strategy": "hypothesis"},
                {"id": "G1", "goal": "Derive False from the assumption", "depth": 1, "strategy": "simplification"},
            ]
        # Default: single goal
        return [{"id": "G0", "goal": goal, "depth": 0, "strategy": strategy}]

    def _induction_decompose(self, goal: str, language: str) -> list[dict]:
        var = self._find_induction_var(goal) or "n"
        base_goal = goal.replace(var, "0") if var in goal else f"{goal} [base case: {var}=0]"
        step_goal = f"Inductive step: assuming {goal} for {var}, prove for {var}+1"
        return [
            {"id": "G0", "goal": f"Base case: {base_goal}", "depth": 0, "strategy": "simplification"},
            {"id": "G1", "goal": step_goal, "depth": 0, "strategy": "rewriting"},
        ]

    def _case_decompose(self, goal: str, language: str) -> list[dict]:
        cases = re.findall(r"∣\s*(.+?)(?=∣|$)", goal)
        if not cases:
            cases = ["Case A", "Case B"]
        return [
            {"id": f"G{i}", "goal": f"Prove: {goal} — {c.strip()}", "depth": 0, "strategy": "simplification"}
            for i, c in enumerate(cases[:4])
        ]

    def _find_induction_var(self, goal: str) -> str | None:
        m = re.search(r"∀\s*\(?(\w+)\s*:\s*ℕ", goal)
        if m:
            return m.group(1)
        m = re.search(r"\b(n|k|m)\b", goal)
        return m.group(1) if m else None

    def _identify_helpers(self, goal: str, language: str) -> list[dict]:
        helpers = []
        tokens = re.findall(r"\b[a-zA-Z_]\w*\b", goal)
        common = {"add_comm", "mul_comm", "add_assoc", "Nat.succ_pos", "zero_add"}
        for token in common:
            if any(part in goal.lower() for part in token.lower().split("_")):
                helpers.append({
                    "name": token,
                    "rationale": f"Likely needed to rewrite '{token.replace('_', ' ')}' patterns",
                    "library": "mathlib",
                })
        return helpers[:3]

    def _build_dag(self, subgoals: list[dict]) -> dict:
        nodes = [g["id"] for g in subgoals]
        # Simple linear chain for now
        edges = [{"from": nodes[i], "to": nodes[i + 1]} for i in range(len(nodes) - 1)]
        return {"nodes": nodes, "edges": edges}
