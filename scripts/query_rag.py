"""CLI for running one query against the Target RAG."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.rag.target_rag import TargetRAG


def main() -> int:
    parser = argparse.ArgumentParser(description="Query the indexed Target RAG.")
    parser.add_argument("--query", required=True, help="Question to ask the Target RAG")
    args = parser.parse_args()

    try:
        response = TargetRAG().query(args.query)
    except (RuntimeError, ValueError) as error:
        print(f"Query failed: {error}", file=sys.stderr)
        return 1

    print("Retrieved contexts:")
    for index, context in enumerate(response.retrieved_contexts, start=1):
        snippet = " ".join(context.split())
        if len(snippet) > 500:
            snippet = snippet[:500] + "..."
        print(f"\n[{index}] {snippet}")

    print(f"\nAnswer: {response.actual_output}")
    print(f"Latency (ms): {response.latency_ms:.2f}")
    print(f"Trace ID: {response.trace_id or 'not enabled'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
