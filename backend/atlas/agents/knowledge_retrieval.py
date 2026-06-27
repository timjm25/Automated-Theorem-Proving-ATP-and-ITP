"""Knowledge Retrieval Agent — finds relevant lemmas and similar proofs."""
from __future__ import annotations
import re
from typing import Any

from atlas.agents.base import BaseAgent


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\b[a-zA-Z_]\w*\b", text.lower())


def _tfidf_similarity(query_tokens: list[str], doc_tokens: list[str]) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    q_set = set(query_tokens)
    d_set = set(doc_tokens)
    intersection = q_set & d_set
    if not intersection:
        return 0.0
    return len(intersection) / (len(q_set) ** 0.5 * len(d_set) ** 0.5)


class KnowledgeRetrievalAgent(BaseAgent):
    def __init__(self, db=None):
        super().__init__("knowledge_retrieval", timeout=15.0)
        self._db = db

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        domain = context.get("domain", "general")
        language = context.get("language", "lean4")
        goals = context.get("goals", [])

        query = " ".join(goals) if goals else theorem
        query_tokens = _tokenize(query)

        db_results = self._query_db(query_tokens, domain, language)
        fallback = self._builtin_library(query_tokens, domain)

        all_results = (db_results + fallback)[:10]

        return {
            "retrieved_lemmas": all_results,
            "total_found": len(all_results),
            "query_domain": domain,
            "neighborhoods": self._compute_neighborhoods(all_results),
        }

    def _query_db(self, query_tokens: list[str], domain: str, language: str) -> list[dict]:
        if self._db is None:
            return []
        try:
            from atlas.db.models import TheoremNode
            nodes = self._db.query(TheoremNode).filter(
                TheoremNode.domain == domain,
            ).limit(50).all()
            scored = []
            for node in nodes:
                doc_tokens = _tokenize(node.name + " " + node.statement)
                sim = _tfidf_similarity(query_tokens, doc_tokens)
                if sim > 0.05:
                    scored.append({
                        "id": node.id,
                        "name": node.name,
                        "statement": node.statement,
                        "library": node.library,
                        "language": node.language,
                        "similarity": round(sim, 4),
                        "node_type": node.node_type,
                    })
            scored.sort(key=lambda x: x["similarity"], reverse=True)
            return scored[:5]
        except Exception:
            return []

    def _builtin_library(self, query_tokens: list[str], domain: str) -> list[dict]:
        """Built-in snippet library for common theorems — no DB required."""
        library = [
            {
                "name": "Nat.add_comm",
                "statement": "∀ (n m : ℕ), n + m = m + n",
                "library": "mathlib",
                "language": "lean4",
                "domain": "number_theory",
                "node_type": "lemma",
            },
            {
                "name": "Nat.mul_comm",
                "statement": "∀ (n m : ℕ), n * m = m * n",
                "library": "mathlib",
                "language": "lean4",
                "domain": "number_theory",
                "node_type": "lemma",
            },
            {
                "name": "List.length_append",
                "statement": "∀ (l₁ l₂ : List α), (l₁ ++ l₂).length = l₁.length + l₂.length",
                "library": "mathlib",
                "language": "lean4",
                "domain": "combinatorics",
                "node_type": "lemma",
            },
            {
                "name": "Nat.prime_def_lt_prime",
                "statement": "∀ p : ℕ, Nat.Prime p ↔ 2 ≤ p ∧ ∀ m ∣ p, m = 1 ∨ m = p",
                "library": "mathlib",
                "language": "lean4",
                "domain": "number_theory",
                "node_type": "theorem",
            },
            {
                "name": "Finset.card_union_add_card_inter",
                "statement": "∀ s t : Finset α, (s ∪ t).card + (s ∩ t).card = s.card + t.card",
                "library": "mathlib",
                "language": "lean4",
                "domain": "combinatorics",
                "node_type": "theorem",
            },
            {
                "name": "Real.sqrt_sq",
                "statement": "∀ (x : ℝ), 0 ≤ x → Real.sqrt (x ^ 2) = x",
                "library": "mathlib",
                "language": "lean4",
                "domain": "analysis",
                "node_type": "lemma",
            },
            {
                "name": "mul_comm",
                "statement": "a * b = b * a",
                "library": "mathlib",
                "language": "lean4",
                "domain": "algebra",
                "node_type": "lemma",
            },
            {
                "name": "add_assoc",
                "statement": "(a + b) + c = a + (b + c)",
                "library": "mathlib",
                "language": "lean4",
                "domain": "algebra",
                "node_type": "lemma",
            },
        ]

        scored = []
        for entry in library:
            doc_tokens = _tokenize(entry["name"] + " " + entry["statement"])
            sim = _tfidf_similarity(query_tokens, doc_tokens)
            if domain == entry["domain"] or domain == "general":
                sim += 0.1
            scored.append({**entry, "similarity": round(sim, 4)})

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:5]

    def _compute_neighborhoods(self, lemmas: list[dict]) -> list[dict]:
        """Identify clusters of related lemmas."""
        if not lemmas:
            return []
        by_lib: dict[str, list[str]] = {}
        for lemma in lemmas:
            lib = lemma.get("library", "unknown")
            by_lib.setdefault(lib, []).append(lemma["name"])
        return [{"library": lib, "lemmas": names} for lib, names in by_lib.items()]
