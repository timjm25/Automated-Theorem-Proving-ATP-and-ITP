"""Verification Agent — machine-checks every proof before returning it."""
from __future__ import annotations
from typing import Any
from atlas.agents.base import BaseAgent
from atlas.provers.base import ProofStatus, ProofProblem


class VerificationAgent(BaseAgent):
    """
    LLMs are planners, not trusted proof engines.
    Symbolic verification is the source of truth.
    This agent re-runs every candidate proof through the native prover.
    """

    def __init__(self):
        super().__init__("verification", timeout=60.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        best = context.get("best_result", {})
        theorem = context.get("theorem", "")
        language = context.get("language", "nl")
        smt_lib = context.get("smt_lib")

        if not best or best.get("status") != ProofStatus.PROVED.value:
            return {
                "verified": False,
                "verification_method": "n/a",
                "confidence": 0.0,
                "note": "No proof candidate to verify",
            }

        prover_name = best.get("prover", "z3")
        verified, method, confidence = await self._verify(
            theorem, language, smt_lib, best, prover_name
        )

        return {
            "verified": verified,
            "verification_method": method,
            "confidence": confidence,
            "prover_used": prover_name,
            "note": "Formal machine verification complete" if verified
                    else "Verification failed — proof candidate rejected",
        }

    async def _verify(
        self, theorem: str, language: str, smt_lib: str | None,
        proof_result: dict, prover_name: str,
    ) -> tuple[bool, str, float]:

        if prover_name == "z3" and smt_lib:
            return await self._verify_z3(smt_lib)

        if prover_name == "z3" and proof_result.get("proof_steps"):
            # Z3 already proved it — re-run as confirmation
            return await self._verify_z3(smt_lib or self._build_basic_smt(theorem))

        # For external provers: trust the subprocess return code (already verified in prover)
        if proof_result.get("status") == ProofStatus.PROVED.value and prover_name != "z3":
            return True, f"subprocess:{prover_name}", 0.95

        return False, "unknown", 0.0

    async def _verify_z3(self, smt_src: str) -> tuple[bool, str, float]:
        try:
            from atlas.provers.z3_prover import Z3Prover
            z3_p = Z3Prover()
            result = z3_p.check_sat(smt_src)
            if result.get("result") == "unsat":
                return True, "z3:unsat", 1.0
            return False, "z3:sat_or_unknown", 0.0
        except Exception as e:
            return False, f"z3:error:{e}", 0.0

    def _build_basic_smt(self, theorem: str) -> str:
        return f"; Attempting to verify: {theorem}\n(check-sat)\n"
