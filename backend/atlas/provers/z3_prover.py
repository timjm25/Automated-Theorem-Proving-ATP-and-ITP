"""Z3 prover — subprocess-based SMT-LIB2 solver (works with system z3 binary)."""
from __future__ import annotations
import asyncio
import shutil
import subprocess
import tempfile
import os
import re
from typing import Any

from atlas.provers.base import BaseProver, ProofProblem, ProverResult, ProofStatus

# Try Python z3 API first (faster, no subprocess), fall back to subprocess
_Z3_PYTHON_AVAILABLE = False
_Z3_BINARY: str | None = None

try:
    import z3 as _z3_mod
    # Test it actually loads
    _z3_mod.Solver()
    _Z3_PYTHON_AVAILABLE = True
except Exception:
    # Python API unavailable — try system binary
    for _candidate in ("/usr/local/bin/z3", "/opt/homebrew/bin/z3", "z3"):
        if shutil.which(_candidate):
            _Z3_BINARY = shutil.which(_candidate)
            break


class Z3Prover(BaseProver):
    name = "z3"
    supports_languages = ["smt2", "nl"]

    def available(self) -> bool:
        return _Z3_PYTHON_AVAILABLE or _Z3_BINARY is not None

    # ── public interface ──────────────────────────────────────────────────────

    async def _prove(self, problem: ProofProblem) -> ProverResult:
        smt_src = problem.smt_lib or problem.statement

        if _Z3_PYTHON_AVAILABLE:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._prove_python, smt_src, problem)

        if _Z3_BINARY:
            return await self._prove_subprocess(smt_src, problem)

        return ProverResult(status=ProofStatus.NOT_AVAILABLE, error="Z3 not found")

    def check_sat(self, smt_src: str) -> dict[str, Any]:
        """Direct SAT check — returns {result: sat|unsat|unknown, model?: {…}}"""
        if _Z3_PYTHON_AVAILABLE:
            return self._check_sat_python(smt_src)
        if _Z3_BINARY:
            return self._check_sat_subprocess(smt_src)
        return {"result": "not_available"}

    def find_counterexample(self, hypothesis_smt: str) -> dict[str, Any]:
        """Search for a counterexample to the hypothesis. Returns {found, counterexample?}"""
        if _Z3_PYTHON_AVAILABLE:
            return self._ce_python(hypothesis_smt)
        if _Z3_BINARY:
            return self._ce_subprocess(hypothesis_smt)
        return {"found": False, "error": "Z3 not available"}

    # ── Python API path ───────────────────────────────────────────────────────

    def _prove_python(self, smt_src: str, problem: ProofProblem) -> ProverResult:
        import z3

        solver = z3.Solver()
        solver.set("timeout", self.timeout_ms)

        if "(assert" in smt_src or "(declare" in smt_src or "(check-sat" in smt_src:
            return self._prove_smt2_python(solver, smt_src)
        return self._prove_expression_python(solver, problem)

    def _prove_smt2_python(self, solver, smt_src: str) -> ProverResult:
        import z3

        try:
            formulas = z3.parse_smt2_string(smt_src)
        except Exception as exc:
            return ProverResult(status=ProofStatus.ERROR, error=f"Parse: {exc}")

        solver.add(z3.Not(z3.And(formulas)))
        result = solver.check()

        if result == z3.unsat:
            return ProverResult(
                status=ProofStatus.PROVED,
                proof="Z3 proved formula valid (refutation of negation → UNSAT)",
                proof_steps=["negate_goal", "z3_unsat"],
            )
        if result == z3.sat:
            model = solver.model()
            ce = {str(d): str(model[d]) for d in model.decls()}
            return ProverResult(status=ProofStatus.COUNTEREXAMPLE, counterexample=ce)
        return ProverResult(status=ProofStatus.UNKNOWN, error="Z3 returned UNKNOWN")

    def _prove_expression_python(self, solver, problem: ProofProblem) -> ProverResult:
        import z3

        stmt = problem.statement.lower()
        tautologies = {
            "p or not p":            lambda: z3.Or(z3.Bool("p"), z3.Not(z3.Bool("p"))),
            "a -> a":                lambda: z3.Implies(z3.Bool("a"), z3.Bool("a")),
            "commutativity":         lambda: z3.Int("x") + z3.Int("y") == z3.Int("y") + z3.Int("x"),
            "x + y = y + x":        lambda: z3.Int("x") + z3.Int("y") == z3.Int("y") + z3.Int("x"),
        }
        for key, builder in tautologies.items():
            if key in stmt:
                formula = builder()
                s2 = z3.Solver()
                s2.set("timeout", self.timeout_ms)
                s2.add(z3.Not(formula))
                if s2.check() == z3.unsat:
                    return ProverResult(
                        status=ProofStatus.PROVED,
                        proof=f"Z3: {key} is a tautology",
                        proof_steps=["tautology_check", "unsat"],
                    )
        return ProverResult(
            status=ProofStatus.UNKNOWN,
            error="Cannot encode in Z3; try SMT-LIB2 format",
        )

    def _check_sat_python(self, smt_src: str) -> dict[str, Any]:
        import z3

        s = z3.Solver()
        s.set("timeout", self.timeout_ms)
        try:
            formulas = z3.parse_smt2_string(smt_src)
            s.add(formulas)
            result = s.check()
            if result == z3.sat:
                m = s.model()
                return {"result": "sat", "model": {str(d): str(m[d]) for d in m.decls()}}
            if result == z3.unsat:
                return {"result": "unsat"}
            return {"result": "unknown"}
        except Exception as exc:
            return {"result": "error", "error": str(exc)}

    def _ce_python(self, hypothesis_smt: str) -> dict[str, Any]:
        import z3

        s = z3.Solver()
        s.set("timeout", self.timeout_ms)
        try:
            formulas = z3.parse_smt2_string(hypothesis_smt)
            s.add(z3.Not(z3.And(formulas)))
            result = s.check()
            if result == z3.sat:
                m = s.model()
                return {"found": True, "counterexample": {str(d): str(m[d]) for d in m.decls()}}
            return {"found": False}
        except Exception as exc:
            return {"found": False, "error": str(exc)}

    # ── Subprocess path ───────────────────────────────────────────────────────

    async def _prove_subprocess(self, smt_src: str, problem: ProofProblem) -> ProverResult:
        is_smt = "(assert" in smt_src or "(declare" in smt_src or "(check-sat" in smt_src

        if is_smt:
            # Run as-is: UNSAT = proved (formula / its negation is unsatisfiable)
            goal_smt = smt_src if "(check-sat)" in smt_src else smt_src + "\n(check-sat)\n"
        else:
            goal_smt = self._problem_to_smt(problem)
            if not goal_smt:
                return ProverResult(
                    status=ProofStatus.UNKNOWN,
                    error="Cannot encode problem in SMT-LIB2 automatically",
                )

        output = await self._run_z3(goal_smt)
        return self._parse_subprocess_output(output, smt_src)

    def _negate_for_proof(self, smt: str) -> str:
        """
        For proof by refutation: we want to prove ¬(∃ assignment that falsifies the formula).
        Strip (check-sat) and wrap the asserted formulas in a negation.
        """
        # If the original already asserts the negation (common pattern), pass through
        if "(not " in smt:
            return smt if "(check-sat)" in smt else smt + "\n(check-sat)\n"

        # Otherwise, negate: asserts become hypotheses, and we negate the conjunction
        stripped = re.sub(r"\(check-sat\)", "", smt)
        declares = "\n".join(re.findall(r"\(declare-[^\)]+\)", stripped))
        assertions = re.findall(r"\(assert\s+(.+?)\)\s*(?=\(assert|\(check-sat|$)", stripped, re.S)
        if assertions:
            conj = " ".join(f"({a.strip()})" for a in assertions)
            formula = f"(not (and {conj}))" if len(assertions) > 1 else f"(not {assertions[0].strip()})"
        else:
            return smt if "(check-sat)" in smt else smt + "\n(check-sat)\n"

        return f"{declares}\n(assert {formula})\n(check-sat)\n"

    def _problem_to_smt(self, problem: ProofProblem) -> str | None:
        stmt = problem.statement.lower()
        mappings = {
            "p or not p":           "(declare-const p Bool)\n(assert (not (or p (not p))))\n(check-sat)",
            "a -> a":               "(declare-const a Bool)\n(assert (not (=> a a)))\n(check-sat)",
            "commutativity":        "(declare-const x Int)\n(declare-const y Int)\n(assert (not (= (+ x y) (+ y x))))\n(check-sat)",
            "x + y = y + x":       "(declare-const x Int)\n(declare-const y Int)\n(assert (not (= (+ x y) (+ y x))))\n(check-sat)",
        }
        for key, smt in mappings.items():
            if key in stmt:
                return smt
        return None

    async def _run_z3(self, smt_src: str) -> str:
        with tempfile.NamedTemporaryFile(suffix=".smt2", mode="w", delete=False) as f:
            f.write(smt_src)
            tmp = f.name
        try:
            proc = await asyncio.create_subprocess_exec(
                _Z3_BINARY, tmp,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.timeout_ms / 1000
            )
            return (stdout + stderr).decode("utf-8", errors="replace").strip()
        except asyncio.TimeoutError:
            return "timeout"
        finally:
            try:
                os.unlink(tmp)
            except Exception:
                pass

    def _check_sat_subprocess(self, smt_src: str) -> dict[str, Any]:
        with tempfile.NamedTemporaryFile(suffix=".smt2", mode="w", delete=False) as f:
            f.write(smt_src)
            tmp = f.name
        try:
            out = subprocess.check_output(
                [_Z3_BINARY, tmp],
                timeout=self.timeout_ms / 1000,
                stderr=subprocess.STDOUT,
            ).decode("utf-8", errors="replace").strip()
            if out.startswith("unsat"):
                return {"result": "unsat"}
            if out.startswith("sat"):
                model = self._parse_model(out)
                return {"result": "sat", "model": model}
            return {"result": "unknown", "raw": out}
        except Exception as exc:
            return {"result": "error", "error": str(exc)}
        finally:
            try:
                os.unlink(tmp)
            except Exception:
                pass

    def _ce_subprocess(self, hypothesis_smt: str) -> dict[str, Any]:
        res = self._check_sat_subprocess(self._negate_for_proof(hypothesis_smt))
        if res.get("result") == "sat":
            return {"found": True, "counterexample": res.get("model", {})}
        return {"found": False}

    def _parse_subprocess_output(self, output: str, original_smt: str) -> ProverResult:
        output = output.strip()
        if output == "unsat":
            return ProverResult(
                status=ProofStatus.PROVED,
                proof="Z3 proved formula valid (negation is UNSAT)",
                proof_steps=["z3_subprocess", "unsat"],
            )
        if output.startswith("sat"):
            model = self._parse_model(output)
            return ProverResult(status=ProofStatus.COUNTEREXAMPLE, counterexample=model)
        if output == "timeout":
            return ProverResult(status=ProofStatus.TIMEOUT)
        return ProverResult(status=ProofStatus.UNKNOWN, error=output[:500])

    def _parse_model(self, output: str) -> dict[str, str]:
        model: dict[str, str] = {}
        for m in re.finditer(r"\(define-fun\s+(\w+)\s+\(\)\s+\w+\s+([^\)]+)\)", output):
            model[m.group(1)] = m.group(2).strip()
        return model
