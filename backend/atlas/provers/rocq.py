"""Rocq (Coq) prover adapter."""
from __future__ import annotations
import asyncio
import shutil
import tempfile
import os

from atlas.provers.base import BaseProver, ProofProblem, ProverResult, ProofStatus
from atlas.config import settings


class RocqProver(BaseProver):
    name = "rocq"
    supports_languages = ["coq", "rocq"]

    def available(self) -> bool:
        return shutil.which(settings.ROQ_PATH) is not None

    async def _prove(self, problem: ProofProblem) -> ProverResult:
        if not self.available():
            return ProverResult(
                status=ProofStatus.NOT_AVAILABLE,
                error="Rocq/Coq is not installed. Install from https://rocq-prover.org",
            )

        coq_src = self._build_coq_source(problem)

        with tempfile.NamedTemporaryFile(suffix=".v", mode="w", delete=False) as f:
            f.write(coq_src)
            tmp_path = f.name

        try:
            proc = await asyncio.create_subprocess_exec(
                settings.ROQ_PATH,
                "-l", tmp_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=self.timeout_ms / 1000
            )
            output = (stdout + stderr).decode("utf-8", errors="replace")

            if proc.returncode == 0:
                return ProverResult(
                    status=ProofStatus.PROVED,
                    proof=coq_src,
                    proof_steps=["Qed."],
                )
            return ProverResult(status=ProofStatus.FAILED, error=output[:2000])
        except asyncio.TimeoutError:
            return ProverResult(status=ProofStatus.TIMEOUT)
        finally:
            os.unlink(tmp_path)

    def _build_coq_source(self, problem: ProofProblem) -> str:
        if "Theorem" in problem.statement or "Lemma" in problem.statement:
            return problem.statement
        return f"""Theorem auto_theorem : {problem.goal or problem.statement}.
Proof.
  auto.
Qed.
"""
