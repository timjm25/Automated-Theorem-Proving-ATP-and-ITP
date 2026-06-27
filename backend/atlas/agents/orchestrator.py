"""Orchestrator — runs the full agent pipeline for a proof request."""
from __future__ import annotations
import asyncio
import time
import uuid
from typing import Any, Callable, Awaitable

from atlas.agents.base import AgentResult, AgentStatus
from atlas.agents.problem_understanding import ProblemUnderstandingAgent
from atlas.agents.strategy_planner import StrategyPlannerAgent
from atlas.agents.knowledge_retrieval import KnowledgeRetrievalAgent
from atlas.agents.decomposition import DecompositionAgent
from atlas.agents.atp import ATPAgent
from atlas.agents.interactive import InteractiveAgent
from atlas.agents.neural_search import NeuralSearchAgent
from atlas.agents.verification import VerificationAgent
from atlas.agents.counterexample import CounterexampleAgent
from atlas.agents.proof_repair import ProofRepairAgent
from atlas.agents.proof_compression import ProofCompressionAgent
from atlas.agents.translation import TranslationAgent


ProgressCallback = Callable[[str, dict], Awaitable[None]]


class Orchestrator:
    """
    Pipeline:
    1. ProblemUnderstanding  → parse, detect language/domain
    2. KnowledgeRetrieval    → find similar lemmas
    3. StrategyPlanner       → rank proof strategies
    4. Decomposition         → split into subgoals
    5. ATP                   → run provers in parallel
    6. NeuralSearch          → LLM-guided tactic search (if ATP fails)
    7. Interactive           → tactic suggestion
    8. Verification          → machine-check every proof
    9. Counterexample        → search if proof failed
    10. ProofRepair          → repair if broken
    11. ProofCompression     → optimize length
    12. Translation          → optional cross-language output
    """

    async def run(
        self,
        theorem: str,
        language: str = "auto",
        strategy: str = "auto",
        timeout: int = 120,
        target_language: str | None = None,
        db=None,
        on_progress: ProgressCallback | None = None,
    ) -> dict[str, Any]:
        proof_id = str(uuid.uuid4())
        start = time.monotonic()
        ctx: dict[str, Any] = {
            "proof_id": proof_id,
            "theorem": theorem,
            "language": language,
            "strategy": strategy,
            "target_language": target_language or language,
        }
        trace: list[dict] = []

        async def step(agent, extra: dict | None = None) -> dict:
            if extra:
                ctx.update(extra)
            result: AgentResult = await agent.run(ctx)
            trace.append(result.to_dict())
            if result.status == AgentStatus.SUCCESS:
                ctx.update(result.output)
            if on_progress:
                await on_progress(agent.agent_type, result.to_dict())
            return result.output if result.status == AgentStatus.SUCCESS else {}

        # Phase 1: Understand + Retrieve + Plan (parallel)
        pu, kr, sp = (
            ProblemUnderstandingAgent(),
            KnowledgeRetrievalAgent(db=db),
            StrategyPlannerAgent(),
        )
        pu_out = await step(pu)

        # KR and SP can run in parallel after PU
        kr_task = asyncio.create_task(kr.run({**ctx}))
        sp_task = asyncio.create_task(sp.run({**ctx}))
        kr_result, sp_result = await asyncio.gather(kr_task, sp_task)

        trace.append(kr_result.to_dict())
        trace.append(sp_result.to_dict())
        if kr_result.status == AgentStatus.SUCCESS:
            ctx.update(kr_result.output)
        if sp_result.status == AgentStatus.SUCCESS:
            ctx.update(sp_result.output)

        # Phase 2: Decompose
        await step(DecompositionAgent())

        # Phase 3: ATP (primary symbolic proving)
        await step(ATPAgent())

        # Phase 4: Neural search (if not yet proved)
        if not ctx.get("proved"):
            await step(NeuralSearchAgent())

        # Phase 5: Interactive tactic suggestion
        await step(InteractiveAgent())

        # Phase 6: Verify — symbolic check is mandatory
        await step(VerificationAgent())

        # Phase 7: Counterexample search (only if failed)
        if not ctx.get("proved"):
            await step(CounterexampleAgent())
            await step(ProofRepairAgent())

        # Phase 8: Compress + Translate
        if ctx.get("proved"):
            await step(ProofCompressionAgent())
            if target_language and target_language != ctx.get("language"):
                await step(TranslationAgent())

        elapsed = (time.monotonic() - start) * 1000
        proved = ctx.get("proved", False)
        verified = ctx.get("verified", False)

        return {
            "proof_id": proof_id,
            "status": "proved" if (proved and verified) else
                      ("counterexample" if ctx.get("counterexample") else "failed"),
            "theorem": theorem,
            "language": ctx.get("language", language),
            "domain": ctx.get("domain", "general"),
            "proof_text": ctx.get("compressed_proof") or ctx.get("proof_text"),
            "proof_steps": ctx.get("proof_steps", []),
            "counterexample": ctx.get("counterexample"),
            "agents_trace": trace,
            "provers_used": ctx.get("provers_tried", []),
            "confidence": ctx.get("confidence", 1.0 if (proved and verified) else 0.0),
            "elapsed_ms": round(elapsed, 2),
            "retrieved_lemmas": ctx.get("retrieved_lemmas", []),
            "ranked_strategies": ctx.get("ranked_strategies", []),
            "tactic_suggestions": ctx.get("tactic_suggestions", []),
            "translated_proof": ctx.get("translated_proof"),
            "verification_method": ctx.get("verification_method", "n/a"),
        }
