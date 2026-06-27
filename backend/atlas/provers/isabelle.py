"""Isabelle/HOL prover adapter."""
from __future__ import annotations
import asyncio
import shutil
import tempfile
import os

from atlas.provers.base import BaseProver, ProofProblem, ProverResult, ProofStatus
from atlas.config import settings


class IsabelleProver(BaseProver):
    name = "isabelle"
    supports_languages = ["isabelle", "hol"]

    def available(self) -> bool:
        return shutil.which(settings.ISABELLE_PATH) is not None

    async def _prove(self, problem: ProofProblem) -> ProverResult:
        if not self.available():
            return ProverResult(
                status=ProofStatus.NOT_AVAILABLE,
                error="Isabelle is not installed. Install from https://isabelle.in.tum.de",
            )

        thy_src = self._build_theory(problem)

        with tempfile.NamedTemporaryFile(suffix=".thy", mode="w", delete=False) as f:
            f.write(thy_src)
            tmp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                settings.ISABELLE_PATH, "process",
                "-f", tmp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.timeout_ms / 1000
            )
            output = (stdout + stderr).decode("utf-8", errors="replace")

            if proc.returncode == 0 and "FAILED" not in output:
                return ProverResult(
                    status=ProofStatus.PROVED,
                    proof=thy_src,
                    proof_steps=["sledgehammer", "done"],
                )
            return ProverResult(status=ProofStatus.FAILED, error=output[:2000])
        except asyncio.TimeoutError:
            return ProverResult(status=ProofStatus.TIMEOUT)
        finally:
            os.unlink(tmp_path)

    def _build_theory(self, problem: ProofProblem) -> str:
        if "theory" in problem.statement.lower():
            return problem.statement
        return f"""theory AutoProof
  imports Main
begin

lemma auto_lemma: \"{problem.goal or problem.statement}\"
  by (sledgehammer)

end
"""
