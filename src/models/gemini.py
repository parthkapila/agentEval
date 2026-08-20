"""Factories for the Google Gemini models used by the pipeline."""

from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from src.config import settings


EMBEDDING_MODEL = "text-embedding-004"


def _require_api_key() -> None:
    if not settings.has_gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing or empty. Set it in .env before creating Gemini models."
        )


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Create the configured Google embedding model."""
    _require_api_key()
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)


def get_llm() -> ChatGoogleGenerativeAI:
    """Create the configured Gemini chat model with deterministic output."""
    _require_api_key()
    return ChatGoogleGenerativeAI(model=settings.target_model, temperature=0)
