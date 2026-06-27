"""Proof Repair Agent — identifies broken tactics and regenerates only failed regions."""
from __future__ import annotations
import re
from typing import Any
from atlas.agents.base import BaseAgent


_KNOWN_ERRORS = [
    (r"unknown tactic '(\w+)'", "tactic_not_found"),
    (r"type mismatch", "type_mismatch"),
    (r"failed to synthesize", "typeclass_missing"),
    (r"unsolved goals", "open_goals"),
    (r"application type mismatch", "app_type_mismatch"),
    (r"function expected", "expected_function"),
    (r"cannot evaluate", "eval_failure"),
]

_TACTIC_REPLACEMENTS = {
    "omega": ["linarith", "norm_num", "decide"],
    "linarith": ["omega", "norm_num", "ring"],
    "simp": ["simp only [*]", "simp_all", "aesop"],
    "ring": ["ring_nf", "simp [mul_comm, add_comm]"],
    "decide": ["native_decide", "norm_num"],
    "exact": ["assumption", "trivial"],
    "aesop": ["tauto", "simp; ring", "omega"],
}


class ProofRepairAgent(BaseAgent):
    def __init__(self):
        super().__init__("proof_repair", timeout=20.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        proved = context.get("proved", False)
        error = context.get("best_result", {}).get("error", "")
        proof_text = context.get("best_result", {}).get("proof", "")
        language = context.get("language", "lean4")

        if proved:
            return {"repair_needed": False, "repaired_proof": None}

        error_type = self._classify_error(error)
        suggestions = self._generate_suggestions(error_type, proof_text, language, error)
        patched = self._apply_patch(proof_text, error_type, suggestions, language)

        return {
            "repair_needed": True,
            "error_type": error_type,
            "suggestions": suggestions,
            "patched_proof": patched,
            "repair_strategy": self._choose_repair_strategy(error_type),
        }

    def _classify_error(self, error: str) -> str:
        for pattern, etype in _KNOWN_ERRORS:
            if re.search(pattern, error or "", re.I):
                return etype
        return "unknown_error"

    def _generate_suggestions(
        self, error_type: str, proof_text: str, language: str, error: str
    ) -> list[dict]:
        suggestions = []

        if error_type == "tactic_not_found":
            m = re.search(r"unknown tactic '(\w+)'", error or "")
            if m:
                broken = m.group(1)
                replacements = _TACTIC_REPLACEMENTS.get(broken, ["auto", "tauto"])
                for rep in replacements[:3]:
                    suggestions.append({
                        "action": "replace_tactic",
                        "from": broken,
                        "to": rep,
                        "rationale": f"'{broken}' unavailable; '{rep}' is a compatible alternative",
                    })

        elif error_type == "open_goals":
            suggestions.append({
                "action": "add_tactic",
                "tactic": "sorry" if language == "lean4" else "admit.",
                "rationale": "Temporarily close open goals to identify which sub-proof is failing",
            })
            suggestions.append({
                "action": "add_tactic",
                "tactic": "all_goals simp" if language == "lean4" else "all goals: auto.",
                "rationale": "Attempt to close all open goals with simplification",
            })

        elif error_type == "type_mismatch":
            suggestions.append({
                "action": "insert_coercion",
                "rationale": "Add explicit type coercion or cast between numeric types",
            })

        if not suggestions:
            suggestions.append({
                "action": "full_regeneration",
                "rationale": "Could not identify a local fix; recommend regenerating proof section",
            })

        return suggestions

    def _apply_patch(
        self, proof_text: str, error_type: str, suggestions: list[dict], language: str
    ) -> str | None:
        if not proof_text or not suggestions:
            return None

        patch = proof_text
        for s in suggestions[:1]:
            if s["action"] == "replace_tactic":
                patch = patch.replace(s["from"], s["to"], 1)
        return patch if patch != proof_text else None

    def _choose_repair_strategy(self, error_type: str) -> str:
        mapping = {
            "tactic_not_found": "replace_failed_tactic",
            "open_goals": "add_closing_tactics",
            "type_mismatch": "insert_coercion",
            "typeclass_missing": "add_instance_import",
            "unknown_error": "full_regeneration",
        }
        return mapping.get(error_type, "full_regeneration")
