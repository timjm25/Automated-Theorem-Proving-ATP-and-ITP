from __future__ import annotations
import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite:///./atlas.db"

    # ── LLM ───────────────────────────────────────────────────────────────────
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    LLM_PROVIDER: str = "none"          # "anthropic" | "openai" | "none"
    LLM_MODEL: str = "claude-sonnet-4-6"

    # ── Prover paths (graceful fallback if not installed) ─────────────────────
    LEAN4_PATH: str = "lean"
    ROQ_PATH: str = "coqtop"
    ISABELLE_PATH: str = "isabelle"
    VAMPIRE_PATH: str = "vampire"
    E_PROVER_PATH: str = "eprover"
    HOL_LIGHT_PATH: str = "ocaml"
    METAMATH_PATH: str = "metamath"

    # ── Z3 (Python-native, always available) ──────────────────────────────────
    Z3_TIMEOUT_MS: int = 30_000

    # ── ATP parallelism ───────────────────────────────────────────────────────
    MAX_PARALLEL_PROVERS: int = 4
    PROOF_TIMEOUT: int = 120

    # ── Research/autonomous mode ──────────────────────────────────────────────
    AUTONOMOUS_MODE: bool = False
    CONJECTURE_GENERATION: bool = False

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    @property
    def has_anthropic(self) -> bool:
        return bool(self.ANTHROPIC_API_KEY)

    @property
    def has_openai(self) -> bool:
        return bool(self.OPENAI_API_KEY)


settings = Settings()
