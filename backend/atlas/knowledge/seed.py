"""Seed the knowledge graph with representative theorems from Mathlib, AFP, HOL, Metamath."""
from __future__ import annotations

_SEED_THEOREMS = [
    # Mathlib — Number Theory
    ("Nat.add_comm", "∀ (n m : ℕ), n + m = m + n", "lemma", "mathlib", "lean4", "number_theory",
     ["commutativity", "natural_numbers"]),
    ("Nat.mul_comm", "∀ (n m : ℕ), n * m = m * n", "lemma", "mathlib", "lean4", "number_theory",
     ["commutativity", "multiplication"]),
    ("Nat.add_assoc", "∀ (n m k : ℕ), n + m + k = n + (m + k)", "lemma", "mathlib", "lean4",
     "number_theory", ["associativity"]),
    ("Nat.zero_add", "∀ (n : ℕ), 0 + n = n", "lemma", "mathlib", "lean4", "number_theory",
     ["zero", "identity"]),
    ("Nat.prime_def_lt_prime",
     "∀ p : ℕ, Nat.Prime p ↔ 2 ≤ p ∧ ∀ m, m ∣ p → m = 1 ∨ m = p",
     "theorem", "mathlib", "lean4", "number_theory", ["prime", "divisibility"]),
    ("Nat.infinite_primes", "∀ n : ℕ, ∃ p, n ≤ p ∧ Nat.Prime p",
     "theorem", "mathlib", "lean4", "number_theory", ["prime", "infinity"]),
    # Mathlib — Algebra
    ("mul_comm", "∀ (a b : α) [CommMul α], a * b = b * a",
     "lemma", "mathlib", "lean4", "algebra", ["commutativity"]),
    ("add_left_cancel", "∀ (a b c : α) [AddLeftCancel α], a + b = a + c → b = c",
     "lemma", "mathlib", "lean4", "algebra", ["cancellation"]),
    # Mathlib — Analysis
    ("Real.sqrt_sq", "∀ (x : ℝ), 0 ≤ x → Real.sqrt (x ^ 2) = x",
     "lemma", "mathlib", "lean4", "analysis", ["sqrt", "square"]),
    ("Real.tendsto_atTop_atTop",
     "∀ (f : ℕ → ℝ), Filter.Tendsto f Filter.atTop Filter.atTop → ∀ C, ∃ N, ∀ n ≥ N, f n ≥ C",
     "theorem", "mathlib", "lean4", "analysis", ["limit", "divergence"]),
    # Mathlib — Combinatorics
    ("Finset.card_union_add_card_inter",
     "∀ (s t : Finset α), (s ∪ t).card + (s ∩ t).card = s.card + t.card",
     "theorem", "mathlib", "lean4", "combinatorics", ["inclusion-exclusion"]),
    # Rocq (Coq) — AFP
    ("plus_comm_coq", "forall n m : nat, n + m = m + n",
     "lemma", "coq_stdlib", "rocq", "number_theory", ["commutativity"]),
    ("app_assoc_coq", "forall (A : Type) (l m n : list A), l ++ m ++ n = (l ++ m) ++ n",
     "theorem", "coq_stdlib", "rocq", "combinatorics", ["list", "associativity"]),
    # Isabelle/HOL
    ("nat_add_commute",
     "∀ m n :: nat. m + n = n + m",
     "lemma", "isabelle_hol", "isabelle", "number_theory", ["commutativity"]),
    ("dvd_trans_isabelle",
     "a dvd b ⟹ b dvd c ⟹ a dvd c",
     "lemma", "isabelle_hol", "isabelle", "number_theory", ["divisibility", "transitivity"]),
    # HOL Light
    ("ADD_SYM", "!m n. m + n = n + m", "theorem", "hol_light", "hol", "number_theory",
     ["commutativity"]),
    # Metamath
    ("addcom", "( A + B ) = ( B + A )", "theorem", "metamath_set", "metamath", "algebra",
     ["commutativity"]),
]

_SEED_EDGES = [
    ("Nat.add_comm",   "Nat.mul_comm",   "analogous-to"),
    ("Nat.add_assoc",  "Nat.add_comm",   "used-with"),
    ("Nat.zero_add",   "Nat.add_comm",   "depends-on"),
    ("Nat.prime_def_lt_prime", "Nat.infinite_primes", "depends-on"),
    ("Real.sqrt_sq",   "Real.tendsto_atTop_atTop", "used-with"),
    ("Finset.card_union_add_card_inter", "Nat.add_comm", "depends-on"),
]


def seed_knowledge_graph(graph) -> None:
    """Idempotently seed the knowledge graph with built-in theorems."""
    name_to_id: dict[str, str] = {}

    for row in _SEED_THEOREMS:
        name, stmt, ntype, lib, lang, dom, tags = row
        try:
            nid = graph.add_node(
                name=name, statement=stmt, node_type=ntype,
                library=lib, language=lang, domain=dom, tags=tags,
            )
            if nid:
                name_to_id[name] = nid
        except Exception:
            pass

    for src_name, tgt_name, rel in _SEED_EDGES:
        src_id = name_to_id.get(src_name)
        tgt_id = name_to_id.get(tgt_name)
        if src_id and tgt_id:
            try:
                graph.add_edge(src_id, tgt_id, rel)
            except Exception:
                pass
