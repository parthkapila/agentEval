"""Application settings loaded from the local environment."""

import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Phase 1 application configuration."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    target_model: str = "gemini-1.5-flash"
    embedding_model: str = "text-embedding-004"

    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k: int = 4
    chroma_persist_dir: Path = Path("./chroma_db")
    chroma_collection: str = "rag_eval_kb"
    data_source_dir: Path = Path("./data/source")

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    @property
    def resolved_chroma_persist_dir(self) -> Path:
        """Return the ChromaDB directory resolved from the project root."""
        return self._resolve_path(self.chroma_persist_dir)

    @property
    def resolved_data_source_dir(self) -> Path:
        """Return the source-data directory resolved from the project root."""
        return self._resolve_path(self.data_source_dir)

    @staticmethod
    def _resolve_path(path: Path) -> Path:
        if path.is_absolute():
            return path
        return PROJECT_ROOT / path

    @property
    def has_gemini_api_key(self) -> bool:
        return bool(self.gemini_api_key.strip())


settings = Settings()
os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
if settings.langfuse_public_key:
    os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
if settings.langfuse_secret_key:
    os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
if settings.langfuse_host:
    os.environ["LANGFUSE_HOST"] = settings.langfuse_host
