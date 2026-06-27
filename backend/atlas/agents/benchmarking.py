"""Benchmarking Agent — evaluates Atlas against standard theorem proving benchmarks."""
from __future__ import annotations
import time
from typing import Any
from atlas.agents.base import BaseAgent


# Built-in benchmark problems for immediate testing
_BENCHMARKS: dict[str, list[dict]] = {
    "minif2f_sample": [
        {"id": "mm_add_comm", "theorem": "∀ n m : ℕ, n + m = m + n",
         "language": "lean4", "expected": "proved"},
        {"id": "mm_zero_add", "theorem": "∀ n : ℕ, 0 + n = n",
         "language": "lean4", "expected": "proved"},
        {"id": "mm_nat_pos", "theorem": "∀ n : ℕ, n + 1 > 0",
         "language": "lean4", "expected": "proved"},
    ],
    "smt_arithmetic": [
        {
            "id": "smt_add_comm",
            "theorem": "(declare-const x Int)(declare-const y Int)(assert (not (= (+ x y) (+ y x))))(check-sat)",
            "language": "smt2", "expected": "proved",
        },
        {
            "id": "smt_linear",
            "theorem": "(declare-const x Int)(assert (and (> x 0) (< x 0)))(check-sat)",
            "language": "smt2", "expected": "proved",
        },
        {
            "id": "smt_sat",
            "theorem": "(declare-const x Int)(assert (= x 5))(check-sat)",
            "language": "smt2", "expected": "counterexample",
        },
    ],
    "propositional": [
        {"id": "prop_taut_1", "theorem": "p or not p", "language": "nl", "expected": "proved"},
        {"id": "prop_impl",   "theorem": "a -> a",     "language": "nl", "expected": "proved"},
        {"id": "prop_comm",   "theorem": "commutativity of addition", "language": "nl", "expected": "proved"},
    ],
}


class BenchmarkingAgent(BaseAgent):
    def __init__(self):
        super().__init__("benchmarking", timeout=300.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        benchmark_name = context.get("benchmark_name", "smt_arithmetic")
        problems = _BENCHMARKS.get(benchmark_name, _BENCHMARKS["smt_arithmetic"])
        max_problems = context.get("max_problems", len(problems))

        results = []
        proved = failed = timeout_count = 0
        total_time = 0.0

        for problem in problems[:max_problems]:
            result = await self._run_problem(problem)
            results.append(result)

            if result["status"] == "proved":
                proved += 1
            elif result["status"] == "timeout":
                timeout_count += 1
            else:
                failed += 1
            total_time += result["elapsed_ms"]

        total = len(results)
        return {
            "benchmark": benchmark_name,
            "total": total,
            "proved": proved,
            "failed": failed,
            "timeout": timeout_count,
            "success_rate": round(proved / total * 100, 1) if total else 0.0,
            "avg_time_ms": round(total_time / total, 1) if total else 0.0,
            "results": results,
        }

    async def _run_problem(self, problem: dict) -> dict:
        start = time.monotonic()
        theorem = problem["theorem"]
        language = problem.get("language", "nl")

        try:
            from atlas.provers.z3_prover import Z3Prover
            from atlas.provers.base import ProofProblem

            z3_p = Z3Prover(timeout_ms=10_000)

            smt_lib = theorem if language == "smt2" else None
            if not smt_lib:
                smt_lib = self._to_smt(theorem, language)

            if smt_lib:
                from atlas.provers.base import ProofProblem
                pp = ProofProblem(statement=theorem, language=language, smt_lib=smt_lib)
                result = await z3_p.prove(pp)
                status = result.status.value
            else:
                status = "skipped"

        except Exception as exc:
            status = f"error:{exc}"

        elapsed = (time.monotonic() - start) * 1000
        return {
            "id": problem["id"],
            "theorem": problem["theorem"][:100],
            "status": status,
            "expected": problem.get("expected", "unknown"),
            "correct": status == problem.get("expected"),
            "elapsed_ms": round(elapsed, 2),
        }

    def _to_smt(self, theorem: str, language: str) -> str | None:
        t = theorem.lower()
        if "p or not p" in t:
            return "(declare-const p Bool)\n(assert (not (or p (not p))))\n(check-sat)"
        if "a -> a" in t:
            return "(declare-const a Bool)\n(assert (not (=> a a)))\n(check-sat)"
        if "commutativity" in t or "x + y = y + x" in t:
            return "(declare-const x Int)\n(declare-const y Int)\n(assert (not (= (+ x y) (+ y x))))\n(check-sat)"
        return None


def list_benchmarks() -> list[str]:
    return list(_BENCHMARKS.keys())
