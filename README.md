# Automated RAG Evaluation Pipeline

This repository is being built in phases. This delivery implements **Phase 1: Scaffolding and Verification** and **Phase 2: Knowledge Base Ingestion and Target RAG**.

Phase 1 establishes the Python package, dependency configuration, environment template, shared settings, Gemini model factories, and a setup verification gate. Phase 2 adds PDF ingestion, ChromaDB indexing, and single-query Target RAG execution. Synthetic test generation, batch evaluation, scoring, and reporting remain deferred.

## Prerequisites

- Python 3.11 or newer
- A Google AI Studio API key for later Gemini usage
- Windows PowerShell, macOS, or Linux shell

## Setup

Run all commands from the repository root.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item .env.example .env
```

### macOS/Linux

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Edit `.env` and set:

```dotenv
GEMINI_API_KEY=your-key-here
```

The remaining values in `.env.example` provide the Phase 2 defaults for model and indexing configuration.

## Verify the Setup

After `pip install -e .` succeeds, run:

```bash
python scripts/verify_setup.py
```

The verification script is read-only and does not make Gemini API calls. A successful run confirms:

- Python 3.11 or newer is active;
- all Phase 1 runtime packages are importable;
- `GEMINI_API_KEY` is present and non-empty; and
- Langfuse keys are reported as optional when they are not configured.

The script exits with code `0` on success and a non-zero code with a clear message when a requirement is not met.

## Configuration

Settings are loaded by `src/config.py` using `pydantic-settings` and `.env`. The configuration exposes `settings.gemini_api_key` and sets `GOOGLE_API_KEY` from it so LangChain's Google integrations can discover the credential.

The shared model factories in `src/models/gemini.py` provide:

- `get_embeddings()`, using exactly `text-embedding-004`;
- `get_llm()`, using `TARGET_MODEL` with `temperature=0`.

Model factories raise a clear error if a Gemini API key is missing. Importing the settings module itself does not require a key, which allows the verification script to report the problem cleanly.

## Phase 2 Usage

After the Phase 1 verification gate passes, place a PDF in `data/source/` or provide its path directly.

Index a PDF:

```bash
python scripts/index_pdf.py --pdf data/source/manual.pdf
python scripts/index_pdf.py --pdf data/source/manual.pdf --reindex
```

The index command reports loaded pages, created chunks, collection name, and the ChromaDB persistence path. Use `--reindex` when the source PDF changes. Empty or unreadable PDFs return a non-zero exit code.

Run one query against the indexed knowledge base:

```bash
python scripts/query_rag.py --query "What is the main topic of this document?"
```

The query command prints retrieved context snippets, the grounded answer, latency in milliseconds, and a Langfuse trace ID when tracing is configured. Without Langfuse keys, tracing is skipped.

## Phase 1 Files

```text
agentEval/
├── .env.example
├── .gitignore
├── README.md
├── PRD.md
├── architecture.md
├── pyproject.toml
├── scripts/
│   └── verify_setup.py
└── src/
    ├── __init__.py
    ├── config.py
    └── models/
        ├── __init__.py
        └── gemini.py
```

## Phase 3 and Later

Later phases will add synthetic test generation, batch execution, LLM-as-a-Judge scoring, Langfuse score reporting, calibration, and CI checks.
