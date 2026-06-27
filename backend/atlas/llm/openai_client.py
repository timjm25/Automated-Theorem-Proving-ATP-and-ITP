from __future__ import annotations
from atlas.llm.base import BaseLLMClient
from atlas.config import settings


class OpenAIClient(BaseLLMClient):
    def available(self) -> bool:
        return settings.has_openai

    async def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            resp = await client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert theorem prover assistant. "
                            "Propose proof plans for formal verification. "
                            "Never claim proofs are correct — only propose tactics."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content or ""
        except Exception as exc:
            raise RuntimeError(f"OpenAI API error: {exc}") from exc
