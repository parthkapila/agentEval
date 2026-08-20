"""PDF loading for the knowledge base."""

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document


def load_pdf(path: Path) -> list[Document]:
    """Load a PDF and normalize its source and page metadata."""
    pdf_path = Path(path)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a PDF file: {pdf_path}")

    documents = PyPDFLoader(str(pdf_path)).load()
    for document in documents:
        document.metadata["source"] = pdf_path.name
        document.metadata["page"] = document.metadata.get("page", 0)
    return documents
