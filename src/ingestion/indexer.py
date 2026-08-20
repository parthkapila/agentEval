"""Build and access the persistent Chroma knowledge base."""

from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_core.retrievers import BaseRetriever
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import settings
from src.ingestion.pdf_loader import load_pdf
from src.models.gemini import get_embeddings


def _collection_exists() -> bool:
    client = chromadb.PersistentClient(path=str(settings.resolved_chroma_persist_dir))
    return any(
        (collection if isinstance(collection, str) else collection.name)
        == settings.chroma_collection
        for collection in client.list_collections()
    )


def _open_store() -> Chroma:
    return Chroma(
        collection_name=settings.chroma_collection,
        persist_directory=str(settings.resolved_chroma_persist_dir),
        embedding_function=get_embeddings(),
    )


def build_index(pdf_path: Path, *, force: bool = False) -> Chroma:
    """Create or reuse the persistent Chroma index for a PDF."""
    if _collection_exists() and not force:
        return _open_store()

    documents = load_pdf(pdf_path)
    if not documents or not any(document.page_content.strip() for document in documents):
        raise ValueError(f"PDF contains no extractable text: {pdf_path}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = splitter.split_documents(documents)
    if not chunks:
        raise ValueError(f"PDF produced no text chunks: {pdf_path}")

    settings.resolved_chroma_persist_dir.mkdir(parents=True, exist_ok=True)
    if force and _collection_exists():
        client = chromadb.PersistentClient(path=str(settings.resolved_chroma_persist_dir))
        client.delete_collection(settings.chroma_collection)

    return Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=settings.chroma_collection,
        persist_directory=str(settings.resolved_chroma_persist_dir),
    )


def get_retriever(k: int | None = None) -> BaseRetriever:
    """Return a similarity retriever for the persisted knowledge base."""
    if not _collection_exists():
        raise RuntimeError(
            "Chroma collection is not indexed. Run scripts/index_pdf.py first."
        )

    store = _open_store()
    return store.as_retriever(search_kwargs={"k": k or settings.top_k})
