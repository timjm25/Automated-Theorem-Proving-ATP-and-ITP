"""ATP Coordination Agent — runs multiple provers in parallel, merges results."""
from __future__ import annotations
import asyncio
from typing import Any

from atlas.agents.base import BaseAgent
from atlas.provers.base import ProofStatus, ProofProblem
from atlas.provers.registry import available_provers, get_prover
from atlas.config import settings


class ATPAgent(BaseAgent):
    def __init__(self):
        super().__init__("atp", timeout=float(settings.PROOF_TIMEOUT))

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        language = context.get("language", "nl")
        smt_lib = context.get("smt_lib")
        goal = context.get("goals", [theorem])[0] if context.get("goals") else theorem
        hypotheses = context.get("hypotheses", [])

        problem = ProofProblem(
            statement=theorem,
            language=language,
            smt_lib=smt_lib,
            goal=goal,
            hypotheses=hypotheses,
            timeout_ms=settings.Z3_TIMEOUT_MS,
        )

        # Select provers based on language
        prover_names = self._select_provers(language)
        provers = []
        for name in prover_names:
            try:
                p = get_prover(name, timeout_ms=settings.Z3_TIMEOUT_MS)
                if p.available():
                    provers.append(p)
            except ValueError:
                pass

        if not provers:
            from atlas.provers.z3_prover import Z3Prover
            provers = [Z3Prover(timeout_ms=settings.Z3_TIMEOUT_MS)]

        # Run all selected provers in parallel
        tasks = [p.prove(problem) for p in provers]
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        results = []
        for p, r in zip(provers, raw_results):
            if isinstance(r, Exception):
                results.append({"prover": p.name, "status": "error", "error": str(r)})
            else:
                results.append(r.to_dict())

        # Merge: take the best result
        best = self._merge_results(results)

        return {
            "atp_results": results,
            "best_result": best,
            "provers_tried": [p.name for p in provers],
            "proved": best.get("status") == ProofStatus.PROVED.value,
            "proof_text": best.get("proof"),
            "proof_steps": best.get("proof_steps", []),
            "counterexample": best.get("counterexample"),
        }

    def _select_provers(self, language: str) -> list[str]:
        if language == "lean4":
            return ["lean4", "z3"]
        if language in ("coq", "rocq"):
            return ["rocq", "z3"]
        if language == "isabelle":
            return ["isabelle", "z3", "vampire"]
        if language in ("tptp", "fof", "cnf"):
            return ["vampire", "eprover", "z3"]
        # Default: Z3 for SMT/NL, plus external if available
        return ["z3", "vampire", "eprover"]

    def _merge_results(self, results: list[dict]) -> dict:
        proved = [r for r in results if r.get("status") == ProofStatus.PROVED.value]
        if proved:
            return min(proved, key=lambda r: r.get("elapsed_ms", float("inf")))

        counterex = [r for r in results if r.get("status") == ProofStatus.COUNTEREXAMPLE.value]
        if counterex:
            return counterex[0]

        # Return the "most informative" failure
        for r in results:
            if r.get("status") not in ("not_available", "timeout"):
                return r
        return results[0] if results else {"status": "unknown"}
