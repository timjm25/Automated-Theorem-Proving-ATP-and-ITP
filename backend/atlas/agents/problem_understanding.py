"""Problem Understanding Agent — parses theorem statements in multiple languages."""
from __future__ import annotations
import re
from typing import Any

from atlas.agents.base import BaseAgent


_LANG_PATTERNS = {
    "lean4": [r"\btheorem\b", r"\blemma\b", r"\bdef\b", r"\bby\b", r"#check"],
    "coq": [r"\bTheorem\b", r"\bLemma\b", r"\bProof\b", r"\bQed\b", r"\bCorollary\b"],
    "isabelle": [r"\btheory\b", r"\blemma\b.*:=", r"\bproof\b", r"\bdone\b", r"Isar"],
    "smt2": [r"\(assert\b", r"\(check-sat\b", r"\(declare-", r"\(define-"],
    "tptp": [r"^fof\(", r"^cnf\(", r"^thf\(", r"\$true", r"\$false"],
    "hol": [r"\bHOL\b", r"\b`\|.*\|`\b"],
    "metamath": [r"\$[a-z]\b", r"\$\{", r"\$="],
}

_STRATEGIES = {
    "induction": [r"\bnat\b", r"\blist\b", r"\btree\b", r"\bsucc\b", r"∀.*n.*\bN\b", r"n \+ 1"],
    "contradiction": [r"\bfalse\b", r"⊥", r"¬.*¬", r"not.*not", r"\bcontradict"],
    "rewriting": [r"\brewrite\b", r"\bsimp\b", r"=.*=", r"\bcongruence"],
    "simplification": [r"\bsimp\b", r"\bauto\b", r"\bdecide\b", r"\bnorm_num"],
    "smt_discharge": [r"\bSMT\b", r"\barith\b", r"\blinear\b", r"\bbit-vec"],
    "case_analysis": [r"\bcases\b", r"\bsplit\b", r"\brcases\b", r"\bmatch\b"],
    "algebraic": [r"\bring\b", r"\bfield\b", r"\bgroup\b", r"\bmodule\b"],
}

_DOMAINS = {
    "number_theory": [r"\bprime\b", r"\bdivisib", r"\bgcd\b", r"\bmod\b", r"\bnat\b"],
    "algebra": [r"\bgroup\b", r"\bring\b", r"\bfield\b", r"\bvector\b", r"\blinear\b"],
    "topology": [r"\btopolog", r"\bopen\b.*set", r"\bclosed\b", r"\bcontinuous\b"],
    "logic": [r"\bproposition\b", r"\btautolog", r"\bvalid\b", r"⊢", r"⊨"],
    "analysis": [r"\blimit\b", r"\bcontinuous\b", r"\bdifferenti", r"\bintegral\b"],
    "set_theory": [r"\bsubset\b", r"\bunion\b", r"\bintersect", r"\bempty.*set"],
    "combinatorics": [r"\bpermut", r"\bcombination", r"\bbinomial", r"\bgraph\b"],
    "category_theory": [r"\bfunctor\b", r"\bmorphism\b", r"\bnatural\b.*transform"],
}


class ProblemUnderstandingAgent(BaseAgent):
    def __init__(self):
        super().__init__("problem_understanding", timeout=10.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        theorem = context.get("theorem", "")
        hint_lang = context.get("language", "auto")

        language = hint_lang if hint_lang != "auto" else self._detect_language(theorem)
        domain = self._detect_domain(theorem)
        strategies = self._suggest_strategies(theorem)
        complexity = self._estimate_complexity(theorem)
        goals = self._extract_goals(theorem, language)
        hypotheses = self._extract_hypotheses(theorem, language)
        smt_lib = self._try_convert_to_smt(theorem, language)

        return {
            "language": language,
            "domain": domain,
            "suggested_strategies": strategies,
            "complexity_estimate": complexity,
            "goals": goals,
            "hypotheses": hypotheses,
            "smt_lib": smt_lib,
            "token_count": len(theorem.split()),
            "has_quantifiers": bool(re.search(r"[∀∃]|forall|exists", theorem)),
            "has_induction": bool(re.search(r"\binduction\b|\bnat\b", theorem, re.I)),
        }

    def _detect_language(self, text: str) -> str:
        scores: dict[str, int] = {}
        for lang, patterns in _LANG_PATTERNS.items():
            scores[lang] = sum(1 for p in patterns if re.search(p, text, re.M))
        best = max(scores, key=lambda k: scores[k])
        return best if scores[best] > 0 else "nl"

    def _detect_domain(self, text: str) -> str:
        scores: dict[str, int] = {}
        for domain, patterns in _DOMAINS.items():
            scores[domain] = sum(1 for p in patterns if re.search(p, text, re.I))
        best = max(scores, key=lambda k: scores[k])
        return best if scores[best] > 0 else "general"

    def _suggest_strategies(self, text: str) -> list[str]:
        ranked: list[tuple[int, str]] = []
        for strat, patterns in _STRATEGIES.items():
            score = sum(1 for p in patterns if re.search(p, text, re.I))
            if score > 0:
                ranked.append((score, strat))
        ranked.sort(reverse=True)
        if not ranked:
            return ["simplification", "smt_discharge", "contradiction"]
        return [s for _, s in ranked] or ["simplification"]

    def _estimate_complexity(self, text: str) -> str:
        tokens = len(text.split())
        quantifier_depth = len(re.findall(r"[∀∃]|forall|exists", text, re.I))
        if tokens < 20 and quantifier_depth == 0:
            return "trivial"
        if tokens < 60 and quantifier_depth <= 1:
            return "easy"
        if tokens < 200 and quantifier_depth <= 3:
            return "medium"
        return "hard"

    def _extract_goals(self, text: str, language: str) -> list[str]:
        if language == "lean4":
            m = re.search(r"theorem\s+\w+[^:]*:\s*(.+?)(?:\s*:=|\s*by\b)", text, re.S)
            if m:
                return [m.group(1).strip()]
        if language == "coq":
            m = re.search(r"(?:Theorem|Lemma)\s+\w+\s*:\s*(.+?)\.", text, re.S)
            if m:
                return [m.group(1).strip()]
        if language == "smt2":
            goals = re.findall(r"\(assert\s+(.+?)\)", text, re.S)
            return [g.strip() for g in goals]
        return [text.strip()[:500]]

    def _extract_hypotheses(self, text: str, language: str) -> list[str]:
        hyps: list[str] = []
        if language in ("lean4", "coq"):
            hyps = re.findall(r"\((\w+)\s*:\s*([^)]+)\)", text)
            return [f"{n}: {t}" for n, t in hyps[:10]]
        return []

    def _try_convert_to_smt(self, text: str, language: str) -> str | None:
        if language == "smt2":
            return text
        if language == "nl":
            text_lower = text.lower()
            if "p or not p" in text_lower:
                return "(declare-const p Bool)\n(assert (not (or p (not p))))\n(check-sat)"
            if "x + y = y + x" in text_lower or "commutativity" in text_lower:
                return "(declare-const x Int)\n(declare-const y Int)\n(assert (not (= (+ x y) (+ y x))))\n(check-sat)"
        return None
