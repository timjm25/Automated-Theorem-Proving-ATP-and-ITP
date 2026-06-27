from __future__ import annotations
import asyncio
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    SKIPPED = "skipped"


@dataclass
class AgentResult:
    agent_id: str
    agent_type: str
    status: AgentStatus
    output: dict[str, Any]
    elapsed_ms: float
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status.value,
            "output": self.output,
            "elapsed_ms": round(self.elapsed_ms, 2),
            "error": self.error,
            "metadata": self.metadata,
        }


class BaseAgent(ABC):
    def __init__(self, agent_type: str, timeout: float = 30.0):
        self.agent_id = str(uuid.uuid4())[:8]
        self.agent_type = agent_type
        self.timeout = timeout
        self.status = AgentStatus.IDLE

    async def run(self, context: dict[str, Any]) -> AgentResult:
        start = time.monotonic()
        self.status = AgentStatus.RUNNING
        try:
            output = await asyncio.wait_for(self._execute(context), timeout=self.timeout)
            self.status = AgentStatus.SUCCESS
            return AgentResult(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                status=self.status,
                output=output,
                elapsed_ms=(time.monotonic() - start) * 1000,
            )
        except asyncio.TimeoutError:
            self.status = AgentStatus.TIMEOUT
            return AgentResult(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                status=self.status,
                output={},
                elapsed_ms=(time.monotonic() - start) * 1000,
                error=f"Agent timed out after {self.timeout}s",
            )
        except Exception as exc:
            self.status = AgentStatus.FAILED
            return AgentResult(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                status=self.status,
                output={},
                elapsed_ms=(time.monotonic() - start) * 1000,
                error=str(exc),
            )

    @abstractmethod
    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        ...

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.agent_id} status={self.status}>"
