from __future__ import annotations
from abc import ABC, abstractmethod


class BaseLLMClient(ABC):
    @abstractmethod
    async def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        ...

    @abstractmethod
    def available(self) -> bool:
        ...
