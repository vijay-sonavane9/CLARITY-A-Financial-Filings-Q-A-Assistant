"""Central configuration for Clarity.

Loads settings from the .env file (or environment variables) and exposes a
single `settings` object used across the app. Also defines the curated set of
companies that are pre-indexed by default.
"""

from __future__ import annotations

from pathlib import Path
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Project root = parent of the `app/` directory.
ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings, loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ----- Required secrets -----
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    sec_user_agent: str = Field(default="", alias="SEC_USER_AGENT")

    # ----- Models -----
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    embedding_model: str = Field(default="BAAI/bge-small-en-v1.5", alias="EMBEDDING_MODEL")

    # ----- Storage -----
    data_dir: str = Field(default="data", alias="DATA_DIR")

    # ----- Retrieval / chunking -----
    top_k: int = Field(default=5, alias="TOP_K")
    chunk_size: int = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=150, alias="CHUNK_OVERLAP")

    # ----- Derived paths -----
    @property
    def data_path(self) -> Path:
        p = (ROOT_DIR / self.data_dir).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def filings_path(self) -> Path:
        p = self.data_path / "filings"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def chroma_path(self) -> Path:
        p = self.data_path / "chroma"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def bm25_path(self) -> Path:
        return self.data_path / "bm25_index.pkl"

    def require_groq(self) -> None:
        """Raise a clear error if the Groq key is missing."""
        if not self.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file "
                "(get a free key at https://console.groq.com)."
            )

    def require_user_agent(self) -> None:
        """Raise a clear error if the SEC User-Agent is missing."""
        if not self.sec_user_agent:
            raise RuntimeError(
                "SEC_USER_AGENT is not set. Add it to your .env file, e.g. "
                '"Your Name your-email@example.com" (required by SEC EDGAR).'
            )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()


# ---------------------------------------------------------------------------
# Curated companies that are pre-indexed by default.
# CIK = SEC Central Index Key. These are stable, public identifiers.
# Users can also ingest ANY other company on demand (see ingest.py).
# ---------------------------------------------------------------------------
DEFAULT_COMPANIES: dict[str, dict[str, str]] = {
    "AAPL": {"name": "Apple Inc.", "cik": "0000320193"},
    "MSFT": {"name": "Microsoft Corporation", "cik": "0000789019"},
    "AMZN": {"name": "Amazon.com, Inc.", "cik": "0001018724"},
    "GOOGL": {"name": "Alphabet Inc.", "cik": "0001652044"},
    "META": {"name": "Meta Platforms, Inc.", "cik": "0001326801"},
    "TSLA": {"name": "Tesla, Inc.", "cik": "0001318605"},
    "NVDA": {"name": "NVIDIA Corporation", "cik": "0001045810"},
    "NFLX": {"name": "Netflix, Inc.", "cik": "0001065280"},
}
