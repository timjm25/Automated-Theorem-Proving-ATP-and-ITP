from __future__ import annotations
import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ProofStatus(str, Enum):
    PROVED = "proved"
    COUNTEREXAMPLE = "counterexample"
    UNKNOWN = "unknown"
    TIMEOUT = "timeout"
    ERROR = "error"
    NOT_AVAILABLE = "not_available"


@dataclass
class ProofProblem:
    statement: str
    language: str = "smt2"           # smt2 | lean4 | coq | isabelle | nl
    smt_lib: str | None = None       # pre-parsed SMT-LIB2 string
    hypotheses: list[str] = field(default_factory=list)
    goal: str | None = None
    timeout_ms: int = 30_000


@dataclass
class ProverResult:
    status: ProofStatus
    proof: str | None = None
    proof_steps: list[str] = field(default_factory=list)
    counterexample: dict[str, Any] | None = None
    elapsed_ms: float = 0.0
    prover: str = "unknown"
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "proof": self.proof,
            "proof_steps": self.proof_steps,
            "counterexample": self.counterexample,
            "elapsed_ms": round(self.elapsed_ms, 2),
            "prover": self.prover,
            "error": self.error,
        }


class BaseProver(ABC):
    name: str = "base"
    supports_languages: list[str] = []

    def __init__(self, timeout_ms: int = 30_000):
        self.timeout_ms = timeout_ms

    def available(self) -> bool:
        return True

    async def prove(self, problem: ProofProblem) -> ProverResult:
        if not self.available():
            return ProverResult(
                status=ProofStatus.NOT_AVAILABLE,
                prover=self.name,
                error=f"{self.name} is not installed or available",
            )
        start = time.monotonic()
        try:
            result = await asyncio.wait_for(
                self._prove(problem),
                timeout=self.timeout_ms / 1000,
            )
            result.elapsed_ms = (time.monotonic() - start) * 1000
            result.prover = self.name
            return result
        except asyncio.TimeoutError:
            return ProverResult(
                status=ProofStatus.TIMEOUT,
                prover=self.name,
                elapsed_ms=(time.monotonic() - start) * 1000,
                error=f"Timed out after {self.timeout_ms}ms",
            )
        except Exception as exc:
            return ProverResult(
                status=ProofStatus.ERROR,
                prover=self.name,
                elapsed_ms=(time.monotonic() - start) * 1000,
                error=str(exc),
            )

    @abstractmethod
    async def _prove(self, problem: ProofProblem) -> ProverResult:
        ...
