"""Neural Proof Search Agent — LLM-guided tactic prediction and beam search."""
from __future__ import annotations
from typing import Any
from atlas.agents.base import BaseAgent
from atlas.config import settings


class NeuralSearchAgent(BaseAgent):
    """
    Uses LLM to propose proof plans that symbolic engines then verify.
    LLMs are planners, never trusted proof engines.
    """

    def __init__(self):
        super().__init__("neural_search", timeout=30.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        domain = context.get("domain", "general")
        language = context.get("language", "lean4")
        strategies = context.get("ranked_strategies", [])
        retrieved = context.get("retrieved_lemmas", [])
        proved = context.get("proved", False)

        if proved:
            return {"skipped": True, "reason": "ATP already proved — neural search not needed"}

        if not settings.has_anthropic and not settings.has_openai:
            return self._heuristic_search(theorem, domain, language, strategies, retrieved)

        return await self._llm_search(theorem, domain, language, strategies, retrieved)

    async def _llm_search(
        self, theorem: str, domain: str, language: str,
        strategies: list[dict], retrieved: list[dict],
    ) -> dict[str, Any]:
        prompt = self._build_prompt(theorem, domain, language, strategies, retrieved)

        try:
            if settings.has_anthropic and settings.LLM_PROVIDER == "anthropic":
                from atlas.llm.anthropic_client import AnthropicClient
                client = AnthropicClient()
                response = await client.complete(prompt, max_tokens=1024)
            elif settings.has_openai:
                from atlas.llm.openai_client import OpenAIClient
                client = OpenAIClient()
                response = await client.complete(prompt, max_tokens=1024)
            else:
                return self._heuristic_search(theorem, domain, language, strategies, retrieved)

            tactics = self._parse_tactics(response, language)
            return {
                "proposed_tactics": tactics,
                "proof_plan": response[:2000],
                "source": "llm",
                "model": settings.LLM_MODEL,
                "verified_by_symbolic": False,
            }
        except Exception as exc:
            return {**self._heuristic_search(theorem, domain, language, strategies, retrieved),
                    "llm_error": str(exc)}

    def _heuristic_search(
        self, theorem: str, domain: str, language: str,
        strategies: list[dict], retrieved: list[dict],
    ) -> dict[str, Any]:
        tactic_pools = {
            "lean4": {
                "algebra": ["ring", "linarith", "omega", "norm_num", "field_simp"],
                "number_theory": ["omega", "norm_num", "Nat.rec", "Finset.sum"],
                "logic": ["tauto", "simp", "decide", "propext"],
                "general": ["simp", "aesop", "omega", "ring", "tauto"],
            },
            "rocq": {
                "algebra": ["ring.", "lia.", "auto with zarith.", "field_simplify."],
                "number_theory": ["lia.", "omega.", "induction n."],
                "logic": ["tauto.", "auto.", "decide."],
                "general": ["auto.", "tauto.", "ring.", "lia."],
            },
        }

        pool = tactic_pools.get(language, tactic_pools["lean4"])
        tactics = pool.get(domain, pool["general"])

        top_strategy = strategies[0]["name"] if strategies else "simplification"
        if top_strategy == "induction":
            tactics = ["induction n" if language == "lean4" else "induction n.", *tactics]

        lemma_hints = [f"-- Try: {l['name']}" for l in retrieved[:3]]

        return {
            "proposed_tactics": tactics[:5],
            "lemma_hints": lemma_hints,
            "proof_plan": f"Strategy: {top_strategy}. Tactics to try: {', '.join(tactics[:5])}",
            "source": "heuristic",
            "verified_by_symbolic": False,
        }

    def _build_prompt(
        self, theorem: str, domain: str, language: str,
        strategies: list[dict], retrieved: list[dict],
    ) -> str:
        strat_names = ", ".join(s["name"] for s in strategies[:3])
        lemma_names = ", ".join(l["name"] for l in retrieved[:3])
        return f"""You are an expert in {language} theorem proving.

Theorem to prove ({domain} domain):
{theorem}

Suggested strategies: {strat_names}
Relevant lemmas: {lemma_names or 'none retrieved'}

Generate a concise proof plan with specific {language} tactics.
Remember: your output will be verified by a formal proof assistant — propose only valid tactics.
Format: list each tactic on a separate line prefixed with a number."""

    def _parse_tactics(self, response: str, language: str) -> list[str]:
        import re
        lines = response.splitlines()
        tactics = []
        for line in lines:
            m = re.match(r"^\s*\d+[\.\)]\s*(.+)", line)
            if m:
                tactics.append(m.group(1).strip())
        return tactics[:8] if tactics else [response[:200]]
