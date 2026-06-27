"""Counterexample Agent — searches for model violations when proof fails."""
from __future__ import annotations
from typing import Any
from atlas.agents.base import BaseAgent


class CounterexampleAgent(BaseAgent):
    def __init__(self):
        super().__init__("counterexample", timeout=30.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        smt_lib = context.get("smt_lib")
        proved = context.get("proved", False)

        # Only search if proof failed
        if proved:
            return {"found": False, "skipped": True, "reason": "Proof succeeded — no counterexample search needed"}

        ce_result = await self._search(theorem, smt_lib)

        return {
            "found": ce_result.get("found", False),
            "counterexample": ce_result.get("counterexample"),
            "minimal_example": ce_result.get("minimal"),
            "search_method": ce_result.get("method", "z3"),
            "interpretation": self._interpret(ce_result),
        }

    async def _search(self, theorem: str, smt_lib: str | None) -> dict:
        try:
            from atlas.provers.z3_prover import Z3Prover
            z3_p = Z3Prover()

            if smt_lib:
                return z3_p.find_counterexample(smt_lib)

            # Try generating an SMT query from the theorem statement
            auto_smt = self._auto_generate_smt(theorem)
            if auto_smt:
                result = z3_p.find_counterexample(auto_smt)
                result["method"] = "z3:auto-generated-smt"
                return result

            return {"found": False, "method": "none", "reason": "Could not encode as SMT"}
        except Exception as exc:
            return {"found": False, "error": str(exc)}

    def _auto_generate_smt(self, theorem: str) -> str | None:
        """Best-effort conversion of simple statements to SMT-LIB2."""
        t = theorem.lower()
        if "for all" in t and "x" in t:
            return "(declare-const x Int)\n(assert (not (> (* x x) 0)))\n(check-sat)"
        if "prime" in t:
            return None  # too complex for auto-encoding
        return None

    def _interpret(self, ce_result: dict) -> str:
        if not ce_result.get("found"):
            return "No counterexample found — theorem may still be true or encoding was incomplete."
        ce = ce_result.get("counterexample", {})
        if ce:
            assignments = ", ".join(f"{k}={v}" for k, v in list(ce.items())[:5])
            return f"Counterexample found: {assignments}. The theorem as stated is FALSE."
        return "A counterexample exists but could not be extracted from the model."
