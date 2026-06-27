"""Proof Compression Agent — optimizes proof length, tactic reuse, readability."""
from __future__ import annotations
import re
from typing import Any
from atlas.agents.base import BaseAgent


class ProofCompressionAgent(BaseAgent):
    def __init__(self):
        super().__init__("proof_compression", timeout=10.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        proved = context.get("proved", False)
        proof_text = context.get("best_result", {}).get("proof", "")
        proof_steps = context.get("best_result", {}).get("proof_steps", [])
        language = context.get("language", "lean4")

        if not proved or not proof_text:
            return {"compressed": False, "compressed_proof": None}

        original_lines = [l for l in proof_text.splitlines() if l.strip()]
        original_len = len(original_lines)

        compressed = self._compress(proof_text, proof_steps, language)
        compressed_lines = [l for l in compressed.splitlines() if l.strip()]

        return {
            "compressed": True,
            "compressed_proof": compressed,
            "original_length": original_len,
            "compressed_length": len(compressed_lines),
            "reduction_pct": round((1 - len(compressed_lines) / max(original_len, 1)) * 100, 1),
            "optimizations_applied": self._list_optimizations(proof_text, compressed),
        }

    def _compress(self, proof_text: str, steps: list[str], language: str) -> str:
        text = proof_text

        if language == "lean4":
            text = self._lean4_compress(text)
        elif language in ("coq", "rocq"):
            text = self._coq_compress(text)

        return text

    def _lean4_compress(self, text: str) -> str:
        # Merge consecutive simp calls
        text = re.sub(r"simp\s*\[\s*\]\s*\n\s*simp\s*\[", "simp [", text)
        # Collapse trivial goals
        text = re.sub(r"·\s*exact\s+rfl\s*\n", "  · rfl\n", text)
        # Remove duplicate tactic
        lines = text.splitlines()
        seen: set[str] = set()
        out = []
        for line in lines:
            stripped = line.strip()
            if stripped and stripped not in seen:
                out.append(line)
                if stripped not in ("by", "proof", ""):
                    seen.add(stripped)
            elif not stripped:
                out.append(line)
        return "\n".join(out)

    def _coq_compress(self, text: str) -> str:
        # Merge `auto; auto` to single `auto`
        text = re.sub(r"\bauto\b\s*;\s*\bauto\b", "auto", text)
        # Remove `idtac.`
        text = re.sub(r"\bidtac\b\.", "", text)
        return text

    def _list_optimizations(self, original: str, compressed: str) -> list[str]:
        opts = []
        if len(compressed) < len(original):
            opts.append("removed_duplicate_tactics")
        if "· rfl" in compressed:
            opts.append("collapsed_trivial_goals")
        if len(opts) == 0:
            opts.append("no_further_compression_possible")
        return opts
