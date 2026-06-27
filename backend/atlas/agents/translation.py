"""Translation Agent — translates proofs between Lean 4, Rocq, Isabelle, HOL, SMT-LIB."""
from __future__ import annotations
import re
from typing import Any
from atlas.agents.base import BaseAgent


# Tactic mapping table  source → {target: replacement}
_TACTIC_MAP: dict[str, dict[str, str]] = {
    "lean4": {
        "rocq":     {"simp": "auto", "omega": "lia", "ring": "ring", "decide": "decide",
                     "linarith": "linarith", "tauto": "tauto", "exact": "exact",
                     "intro": "intro", "apply": "apply", "rfl": "reflexivity"},
        "isabelle": {"simp": "simp", "omega": "arith", "ring": "ring", "decide": "decide",
                     "linarith": "linarith", "tauto": "auto", "exact": "exact",
                     "intro": "intro", "apply": "apply", "rfl": "by auto"},
    },
    "rocq": {
        "lean4":    {"auto": "simp", "lia": "omega", "ring": "ring", "decide": "decide",
                     "linarith": "linarith", "tauto": "tauto", "exact": "exact",
                     "intro": "intro", "apply": "apply", "reflexivity": "rfl"},
        "isabelle": {"auto": "auto", "lia": "arith", "ring": "ring", "omega": "omega",
                     "tauto": "auto", "exact": "exact", "intro": "intro", "apply": "apply"},
    },
}


class TranslationAgent(BaseAgent):
    def __init__(self):
        super().__init__("translation", timeout=10.0)

    async def _execute(self, context: dict[str, Any]) -> dict[str, Any]:
        proof_text = context.get("best_result", {}).get("proof") or context.get("proof_text", "")
        source_lang = context.get("language", "lean4")
        target_lang = context.get("target_language", "rocq")
        proved = context.get("proved", False)

        if not proved or not proof_text:
            return {
                "translated": False,
                "note": "No verified proof to translate",
            }

        translation, warnings = self._translate(proof_text, source_lang, target_lang)

        return {
            "translated": True,
            "source_language": source_lang,
            "target_language": target_lang,
            "translated_proof": translation,
            "warnings": warnings,
            "equivalence": "syntactic" if not warnings else "approximate",
        }

    def _translate(self, proof: str, src: str, tgt: str) -> tuple[str, list[str]]:
        if src == tgt:
            return proof, []

        warnings: list[str] = []
        tactic_map = _TACTIC_MAP.get(src, {}).get(tgt, {})

        result = proof
        for src_tac, tgt_tac in tactic_map.items():
            result = re.sub(rf"\b{re.escape(src_tac)}\b", tgt_tac, result)

        result = self._translate_header(result, src, tgt, warnings)

        return result, warnings

    def _translate_header(
        self, proof: str, src: str, tgt: str, warnings: list[str]
    ) -> str:
        if src == "lean4" and tgt == "rocq":
            proof = re.sub(r"\btheorem\b", "Theorem", proof)
            proof = re.sub(r"\blemma\b", "Lemma", proof)
            proof = re.sub(r"\s*:=\s*by\b", ".\nProof.", proof)
            proof = re.sub(r"^(\s*)·", r"\1-", proof, flags=re.M)
            if "Qed." not in proof:
                proof += "\nQed."
        elif src == "rocq" and tgt == "lean4":
            proof = re.sub(r"\bTheorem\b", "theorem", proof)
            proof = re.sub(r"\bLemma\b", "lemma", proof)
            proof = re.sub(r"\.\nProof\.", " := by", proof)
            proof = re.sub(r"\bQed\.\s*$", "", proof.rstrip())
        elif tgt == "isabelle":
            warnings.append("Isabelle translation is approximate — manual review required")
            proof = re.sub(r"\btheorem\b", "lemma", proof)
            proof = f'theory Translation\n  imports Main\nbegin\n\n{proof}\n\nend'
        else:
            warnings.append(f"Translation from {src} to {tgt} is experimental")

        return proof
