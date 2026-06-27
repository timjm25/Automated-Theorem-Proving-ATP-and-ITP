"""Prover registry — discover, register, and query available provers."""
from __future__ import annotations
from typing import Type
from atlas.provers.base import BaseProver
from atlas.provers.z3_prover import Z3Prover
from atlas.provers.lean4 import Lean4Prover
from atlas.provers.rocq import RocqProver
from atlas.provers.isabelle import IsabelleProver
from atlas.provers.vampire import VampireProver, EProver


_REGISTRY: dict[str, Type[BaseProver]] = {
    "z3": Z3Prover,
    "lean4": Lean4Prover,
    "rocq": RocqProver,
    "isabelle": IsabelleProver,
    "vampire": VampireProver,
    "eprover": EProver,
}


def get_prover(name: str, **kwargs) -> BaseProver:
    cls = _REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown prover: {name}. Available: {list(_REGISTRY)}")
    return cls(**kwargs)


def list_provers() -> list[dict]:
    provers = []
    for name, cls in _REGISTRY.items():
        p = cls()
        provers.append({
            "name": name,
            "available": p.available(),
            "supports_languages": p.supports_languages,
        })
    return provers


def available_provers() -> list[BaseProver]:
    return [cls() for cls in _REGISTRY.values() if cls().available()]


def register_prover(name: str, cls: Type[BaseProver]) -> None:
    """Plugin extension point — third parties can register custom provers."""
    _REGISTRY[name] = cls
