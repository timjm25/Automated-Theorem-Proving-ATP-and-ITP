from __future__ import annotations
from atlas.llm.base import BaseLLMClient
from atlas.config import settings


class AnthropicClient(BaseLLMClient):
    def available(self) -> bool:
        return settings.has_anthropic

    async def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            message = await client.messages.create(
                model=settings.LLM_MODEL,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
                system=(
                    "You are an expert theorem prover assistant. "
                    "Propose proof plans that will be verified by formal proof assistants. "
                    "Never claim a theorem is proved — only propose tactics for symbolic verification."
                ),
            )
            return message.content[0].text
        except Exception as exc:
            raise RuntimeError(f"Anthropic API error: {exc}") from exc
