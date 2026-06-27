"""Vampire / E-Prover adapters for first-order ATP (TPTP format)."""
from __future__ import annotations
import asyncio
import shutil
import tempfile
import os
import re

from atlas.provers.base import BaseProver, ProofProblem, ProverResult, ProofStatus
from atlas.config import settings


class VampireProver(BaseProver):
    name = "vampire"
    supports_languages = ["tptp", "fof", "cnf"]

    def available(self) -> bool:
        return shutil.which(settings.VAMPIRE_PATH) is not None

    async def _prove(self, problem: ProofProblem) -> ProverResult:
        if not self.available():
            return ProverResult(
                status=ProofStatus.NOT_AVAILABLE,
                error="Vampire is not installed. Install from https://vprover.github.io",
            )
        return await self._run_prover(settings.VAMPIRE_PATH, problem)

    async def _run_prover(self, exe: str, problem: ProofProblem) -> ProverResult:
        tptp = self._to_tptp(problem)
        with tempfile.NamedTemporaryFile(suffix=".p", mode="w", delete=False) as f:
            f.write(tptp)
            tmp = f.name
        try:
            proc = await asyncio.create_subprocess_exec(
                exe, tmp,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.timeout_ms / 1000
            )
            out = (stdout + stderr).decode("utf-8", errors="replace")
            return self._parse_output(out)
        except asyncio.TimeoutError:
            return ProverResult(status=ProofStatus.TIMEOUT)
        finally:
            os.unlink(tmp)

    def _to_tptp(self, p: ProofProblem) -> str:
        if "fof(" in p.statement or "cnf(" in p.statement:
            return p.statement
        goal = p.goal or p.statement
        return f"fof(conjecture, conjecture, ({goal})).\n"

    def _parse_output(self, out: str) -> ProverResult:
        if "Theorem" in out or "PROVED" in out or "% SZS status Theorem" in out:
            steps = re.findall(r"\d+\. .+", out)
            return ProverResult(status=ProofStatus.PROVED, proof=out[:3000], proof_steps=steps[:20])
        if "Satisfiable" in out or "CounterSatisfiable" in out:
            return ProverResult(status=ProofStatus.COUNTEREXAMPLE, error=out[:2000])
        return ProverResult(status=ProofStatus.UNKNOWN, error=out[:2000])


class EProver(VampireProver):
    name = "eprover"

    def available(self) -> bool:
        return shutil.which(settings.E_PROVER_PATH) is not None

    async def _prove(self, problem: ProofProblem) -> ProverResult:
        if not self.available():
            return ProverResult(
                status=ProofStatus.NOT_AVAILABLE,
                error="E Prover is not installed. Install from https://eprover.org",
            )
        return await self._run_prover(settings.E_PROVER_PATH, problem)

    def _parse_output(self, out: str) -> ProverResult:
        if "Proof found!" in out or "# SZS status Theorem" in out:
            return ProverResult(status=ProofStatus.PROVED, proof=out[:3000])
        if "Satisfiable" in out or "# SZS status Satisfiable" in out:
            return ProverResult(status=ProofStatus.COUNTEREXAMPLE)
        return ProverResult(status=ProofStatus.UNKNOWN, error=out[:2000])
