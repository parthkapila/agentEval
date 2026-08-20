# Automated RAG Evaluation Pipeline

## Delivery Scope

This document describes **Phase 1 (scaffolding and configuration)** and **Phase 2 (ingestion and Target RAG)**.

The goal of this milestone is to create a virtual environment, install dependencies, configure a Gemini API key, index a PDF into ChromaDB, and run a single query against the Target RAG. The response should be inspectable before the evaluation pipeline is built.

Phases 3-8 are deferred. They are listed for context only and are not implemented in this delivery.

## Technology Stack

| Layer | Choice |
| --- | --- |
| LLM provider | Google AI Studio, using one `GEMINI_API_KEY` |
| Target RAG model | `gemini-1.5-flash` |
| Embeddings | `text-embedding-004` |
| RAG framework | LangChain and `langchain-google-genai` |
| Vector store | ChromaDB, persisted at `./chroma_db` |
| Configuration | `python-dotenv` and `pydantic-settings` |
| Observability | Langfuse `CallbackHandler` on Target RAG only |

## Architecture

```mermaid
flowchart TD
	pdf[Source PDF] --> loader[pdf_loader.py]
	loader --> splitter[RecursiveCharacterTextSplitter]
	splitter --> embed[GoogleGenerativeAIEmbeddings]
	embed --> chroma[ChromaDB]
	query[User query] --> retriever[Chroma retriever]
	chroma --> retriever
	retriever --> prompt[Grounded prompt]
	prompt --> llm[gemini-1.5-flash]
	llm --> response[RAGResponse]
	llm --> langfuse[Langfuse trace]
```

## Project Layout

```text
agentEval/
├── .env.example              # Configuration template
├── .env                      # Local secrets; created by the user
├── .gitignore
├── README.md                 # Phase 1-2 setup and usage
├── architecture.md
├── pyproject.toml             # Editable package installation
├── data/
│   └── source/                # User-provided PDFs
├── chroma_db/                 # Persisted vector store; gitignored
├── scripts/
│   ├── verify_setup.py        # Phase 1 verification gate
│   ├── index_pdf.py           # Phase 2 PDF ingestion
│   └── query_rag.py           # Phase 2 single-query runner
└── src/
	├── __init__.py
	├── config.py              # Settings loaded from .env
	├── models/
	│   ├── __init__.py
	│   └── gemini.py           # LLM and embedding factories
	├── ingestion/
	│   ├── __init__.py
	│   ├── pdf_loader.py
	│   └── indexer.py
	└── rag/
		├── __init__.py
		└── target_rag.py
```

There are intentionally no `testgen/`, `evaluation/`, `pipeline/`, or `tests/` directories in this delivery.

## Configuration

`.env.example` contains the following values:

```dotenv
# Required
GEMINI_API_KEY=

# Models
TARGET_MODEL=gemini-1.5-flash
EMBEDDING_MODEL=text-embedding-004

# Indexing
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K=4
CHROMA_PERSIST_DIR=./chroma_db
CHROMA_COLLECTION=rag_eval_kb

# Optional Langfuse tracing
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
```

`src/config.py` uses `pydantic-settings.BaseSettings` with `.env` as its environment file. It exposes `settings.gemini_api_key`, resolves the ChromaDB and source-data paths, and sets `GOOGLE_API_KEY` from `GEMINI_API_KEY` so LangChain's Google integrations can use it automatically. The API key must be non-empty when the RAG scripts run, but does not need to be validated during module import.

## Dependencies

Phase 1-2 runtime dependencies:

- `langchain`
- `langchain-community`
- `langchain-google-genai`
- `langchain-chroma`
- `chromadb`
- `pypdf`
- `python-dotenv`
- `pydantic-settings`
- `langfuse`

Optional development dependencies:

- `pytest`
- `pytest-mock`

Ragas, DeepEval, and `google-genai` are deferred to later phases.

## Phase 1: Scaffolding and Verification

### Setup workflow

Run these commands from `C:\Users\parth\code\agentEval`.

#### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
Copy-Item .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY=your-key-here`.

#### macOS/Linux

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY=your-key-here`.

Do not run project scripts until `pip install -e .` completes successfully. An optional dependency check on Windows is:

```powershell
pip list | Select-String "langchain|chromadb|langchain-google-genai"
```

### Verification gate

Run:

```bash
python scripts/verify_setup.py
```

The script is read-only and makes no Gemini API calls. It must:

- confirm the Python version is supported;
- confirm all required packages are importable;
- confirm `GEMINI_API_KEY` is present and non-empty; and
- report Langfuse keys as optional when they are missing.

It exits with code `0` on success and a non-zero code with a clear error otherwise. Phase 2 scripts should only be run after this gate passes.

## Phase 2: Ingestion and Target RAG

### PDF loading

`src/ingestion/pdf_loader.py` exposes:

```python
load_pdf(path: Path) -> list[Document]
```

It uses LangChain's `PyPDFLoader` and preserves `source` (filename) and `page` (page number) metadata.

### Indexing

`src/ingestion/indexer.py` exposes:

```python
build_index(pdf_path: Path, *, force: bool = False) -> Chroma
get_retriever(k: int | None = None) -> BaseRetriever
```

`build_index` loads the PDF, splits it with `RecursiveCharacterTextSplitter` using `CHUNK_SIZE` and `CHUNK_OVERLAP`, embeds it with `GoogleGenerativeAIEmbeddings`, and persists it to `CHROMA_PERSIST_DIR` under `CHROMA_COLLECTION`.

If the collection already exists and `force=False`, indexing is skipped and the existing store is returned. Use `force=True` to rebuild a stale index.

### Gemini model factories

`src/models/gemini.py` provides shared factories:

```python
get_embeddings() -> GoogleGenerativeAIEmbeddings
get_llm() -> ChatGoogleGenerativeAI
```

The LLM uses `TARGET_MODEL` with `temperature=0`; embeddings use `EMBEDDING_MODEL`.

### Target RAG

`src/rag/target_rag.py` defines:

```python
@dataclass
class RAGResponse:
	query: str
	actual_output: str
	retrieved_contexts: list[str]
	latency_ms: float
	trace_id: str | None
```

`TargetRAG.query(query)` retrieves the configured top-K chunks, applies the grounded prompt below, invokes the Gemini model, and returns a structured `RAGResponse` with elapsed time:

> Answer using only the provided context. If the answer is not in the context, say you don't know.

When Langfuse keys are configured, the Target RAG attaches a `CallbackHandler` and returns its trace ID. When keys are absent, tracing is skipped and the query still works.

## Manual Usage

Place a PDF in `data/source/`, then index it:

```bash
python scripts/index_pdf.py --pdf data/source/manual.pdf
python scripts/index_pdf.py --pdf data/source/manual.pdf --reindex
```

The indexing script prints the number of pages loaded, chunks created, collection name, and persistence path. Empty or corrupt PDFs produce a clear error and a non-zero exit code.

Query the indexed knowledge base:

```bash
python scripts/query_rag.py --query "What is the main topic of this document?"
```

The query script prints retrieved context snippets (truncated for readability), the answer, `latency_ms`, and the Langfuse `trace_id` when tracing is enabled.

## Phase 2 Verification Checklist

- [ ] Complete the Phase 1 setup workflow.
- [ ] Run `python scripts/verify_setup.py` successfully.
- [ ] Place a PDF in `data/source/`.
- [ ] Run `python scripts/index_pdf.py --pdf data/source/your_file.pdf`.
- [ ] Confirm `chroma_db/` is created.
- [ ] Run `python scripts/query_rag.py --query "..."` with an answerable question.
- [ ] Confirm the answer is non-empty and grounded in retrieved contexts.
- [ ] Confirm latency is printed.
- [ ] If configured, confirm the trace appears in Langfuse.

## Troubleshooting and Risks

| Risk | Mitigation |
| --- | --- |
| Scripts run before installation | README setup order and `verify_setup.py` gate |
| Gemini key is not loaded | `.env.example`, verification, and runtime config validation |
| Empty or corrupt PDF | Indexer reports the problem and exits non-zero |
| Stale Chroma index | Re-run indexing with `--reindex` |
| Langfuse keys are missing | Target RAG skips tracing and continues |

## Build Sequence

```mermaid
gantt
	title Phase 1 and 2 Build Sequence
	dateFormat X
	axisFormat %s
	section Phase 1
	pyproject.toml and .gitignore :p1a, 0, 1
	Config and Gemini models :p1b, 1, 2
	.env.example and README :p1c, 2, 3
	Setup verification script :p1d, 3, 4
	section Phase 2
	PDF loader and indexer :p2a, 4, 5
	Target RAG and Langfuse :p2b, 5, 6
	Index and query scripts :p2c, 6, 7
```

Phase 1 must be completed, including the verification script, before Phase 2 implementation begins.

## Deferred Phases

| Phase | Scope | Dependency |
| --- | --- | --- |
| 3 | Ragas `TestsetGenerator` and synthetic Q&A JSON | Phase 2 verified |
| 4 | Batch runner with rate limiting and resume | Phase 3 |
| 5 | DeepEval RAG triad: faithfulness, answer relevancy, context relevance | Phase 4 |
| 6 | Langfuse score attachment and dashboard drill-down | Phase 5 |
| 7 | Markdown/JSON reports and failure classifier | Phase 6 |
| 8 | Calibration script, sample PDF, smoke tests, and CI gate | Phase 7 |
|  | Additional dependencies: `ragas`, `deepeval`, `google-genai` | Later phases |
```
