"""Interactive Agent — connects to ITP, monitors proof state, suggests next tactics."""
from __future__ import annotations
from typing import Any
from atlas.agents.base import BaseAgent


_TACTIC_SUGGESTIONS: dict[str, list[str]] = {
    "open_goals": ["intro", "apply", "exact", "simp", "omega"],
    "arithmetic": ["omega", "linarith", "norm_num", "ring"],
    "propositional": ["tauto", "decide", "simp", "exact"],
    "inductive": ["induction", "cases", "rcases", "obtain"],
    "equality": ["rfl", "simp [*]", "congr", "subst"],
}


class InteractiveAgent(BaseAgent):
    def __init__(self):
        super().__init__("interactive", timeout=15.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        goal = context.get("goals", [""])[0]
        language = context.get("language", "lean4")
        strategy = context.get("primary_strategy", "simplification")
        proof_state = context.get("proof_state", {})
        proposed_tactics = context.get("proposed_tactics", [])

        suggestions = self._suggest_tactics(goal, language, strategy, proposed_tactics)
        next_tactic = suggestions[0] if suggestions else "sorry"
        autocomplete = self._autocomplete(goal, language)

        return {
            "tactic_suggestions": suggestions,
            "next_tactic": next_tactic,
            "autocomplete_candidates": autocomplete,
            "proof_state_summary": self._summarize_state(proof_state, goal),
            "estimated_depth_remaining": self._estimate_depth(goal, strategy),
        }

    def _suggest_tactics(
        self, goal: str, language: str, strategy: str, neural_tactics: list[str]
    ) -> list[str]:
        suggestions: list[str] = []

        # Start with neural suggestions if available
        suggestions.extend(neural_tactics[:3])

        # Add strategy-specific suggestions
        if strategy == "induction":
            suggestions.extend(_TACTIC_SUGGESTIONS["inductive"])
        elif strategy in ("simplification", "rewriting"):
            suggestions.extend(_TACTIC_SUGGESTIONS["equality"])
        elif strategy == "smt_discharge":
            suggestions.extend(_TACTIC_SUGGESTIONS["arithmetic"])
        elif strategy == "contradiction":
            suggestions.extend(_TACTIC_SUGGESTIONS["propositional"])

        # Default fallback
        suggestions.extend(_TACTIC_SUGGESTIONS["open_goals"])

        # Deduplicate while preserving order
        seen: set[str] = set()
        deduped = []
        for t in suggestions:
            if t not in seen:
                seen.add(t)
                deduped.append(t)

        return deduped[:8]

    def _autocomplete(self, goal: str, language: str) -> list[str]:
        if "∀" in goal or "forall" in goal.lower():
            return ["intro", "intro n", "intro h"]
        if "∃" in goal or "exists" in goal.lower():
            return ["use", "exact ⟨_, _⟩", "refine ⟨?_, ?_⟩"]
        if "=" in goal:
            return ["rfl", "congr 1", "simp [*]"]
        if "∧" in goal or "/\\" in goal:
            return ["constructor", "exact ⟨_, _⟩", "And.intro"]
        if "∨" in goal or "\\/" in goal:
            return ["left", "right", "rcases h with h | h"]
        return ["simp", "aesop", "tauto"]

    def _summarize_state(self, proof_state: dict, goal: str) -> str:
        if not proof_state and not goal:
            return "No proof state available"
        g = goal[:200] if goal else proof_state.get("goal", "unknown")
        return f"Current goal: {g}"

    def _estimate_depth(self, goal: str, strategy: str) -> int:
        depth_map = {"induction": 4, "contradiction": 3, "rewriting": 2,
                     "simplification": 1, "smt_discharge": 1}
        return depth_map.get(strategy, 2)
