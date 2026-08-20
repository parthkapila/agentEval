"""CLI for indexing a PDF into the persistent Chroma knowledge base."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import settings
from src.ingestion.indexer import build_index
from src.ingestion.pdf_loader import load_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description="Index a PDF into ChromaDB.")
    parser.add_argument("--pdf", type=Path, required=True, help="Path to the PDF file")
    parser.add_argument(
        "--reindex",
        action="store_true",
        help="Replace the existing collection before indexing",
    )
    args = parser.parse_args()

    try:
        pages = load_pdf(args.pdf)
        store = build_index(args.pdf, force=args.reindex)
        chunk_count = store._collection.count()
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        print(f"Indexing failed: {error}", file=sys.stderr)
        return 1

    print(f"Pages loaded: {len(pages)}")
    print(f"Chunks created: {chunk_count}")
    print(f"Collection: {settings.chroma_collection}")
    print(f"Persist path: {settings.resolved_chroma_persist_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
