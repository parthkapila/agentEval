# Product Requirements Document

## Automated RAG Evaluation & Regression Testing Pipeline

| Field | Detail |
| --- | --- |
| Project | Automated RAG Evaluation & Regression Testing Pipeline |
| Target environment | Local developer environment |
| Project context | Portfolio project for enterprise LLMOps |
| Related architecture | [architecture.md](architecture.md) |

## 1. Executive Summary

This project delivers an automated evaluation pipeline for stress-testing and quantitatively scoring Retrieval-Augmented Generation (RAG) applications.

The pipeline will:

1. Generate synthetic test data from source documents.
2. Run generated queries against a Target RAG system.
3. Use an LLM-as-a-Judge framework to score factual accuracy and relevancy.
4. Record execution telemetry and evaluation results for regression analysis.

The end goal is a repeatable workflow that identifies quality regressions before they reach users or production systems.

## 2. Business Problem and Value Proposition

RAG applications allow LLMs to answer questions using information beyond their training data. However, manual testing does not scale with document volume, query volume, or application changes. Unmonitored usage can also increase costs while quality degradation remains difficult to detect.

Evaluating RAG quality requires checking whether:

- the retriever found the correct evidence;
- the generated answer is grounded in that evidence; and
- the answer actually addresses the user's question.

This project automates that quality-assurance bottleneck. Enterprise teams can use the resulting evaluation workflow to detect hallucinations, retrieval failures, and regressions as part of development and CI/CD processes.

## 3. Scope

### In Scope

- Build a baseline Target RAG system that serves as the application under test.
- Generate synthetic test questions and ground-truth answers from unstructured PDFs.
- Run generated questions against the Target RAG in batch.
- Implement an LLM-as-a-Judge evaluation engine using a framework such as DeepEval or Ragas.
- Integrate with an observability dashboard to record metrics and per-query results.

### Out of Scope

- Training or building a custom LLM from scratch.
- Deploying the RAG system to a live cloud production environment for end users.

## 4. System Architecture and Core Components

RAG is treated as a modular pipeline so score changes can be attributed to the appropriate stage: indexing, chunking, retrieval, reranking, context assembly, or prompting.

```mermaid
flowchart LR
    source[Source PDF] --> kb[Knowledge Base]
    kb --> target[Target RAG]
    generator[Synthetic Data Generator] --> dataset[Test Dataset]
    dataset --> target
    target --> outputs[Actual Outputs]
    outputs --> judge[Evaluation Engine]
    dataset --> judge
    target --> telemetry[Observability Dashboard]
    judge --> telemetry
```

### 4.1 Knowledge Base

A vector store such as FAISS or ChromaDB stores embedded chunks from a dense source document, such as a standard operating procedure or technical manual.

The knowledge-base pipeline includes:

- document loading;
- text chunking;
- embedding generation;
- vector persistence; and
- similarity retrieval.

### 4.2 Target RAG: The Application Under Test

The Target RAG is a baseline Python application that:

1. receives a user query;
2. retrieves relevant chunks from the vector database;
3. assembles the retrieved context; and
4. passes the query and context to a lightweight LLM such as Claude 3 Haiku or Gemini 1.5 Flash.

The current Phase 1-2 implementation uses Gemini 1.5 Flash and ChromaDB. Its detailed implementation is documented in [architecture.md](architecture.md).

### 4.3 Synthetic Data Generator

A Ragas `TestsetGenerator` ingests the source PDF and produces a structured synthetic test set containing approximately 50-100 edge-case queries and reference answers.

Each generated test case should retain the source context used to create the question and answer, allowing evaluation to compare the Target RAG response with the expected evidence.

### 4.4 Evaluation Engine: LLM-as-a-Judge

The evaluation engine accepts the Target RAG output and scores it against predefined criteria using a capable judge model, such as GPT-4o or Claude 3.5 Sonnet.

The engine should produce numerical scores and supporting metadata for each test case. It must make it possible to distinguish unsupported answers from answers that failed because the relevant evidence was not retrieved.

### 4.5 Observability Dashboard

An observability integration such as Langfuse or Arize Phoenix records per-query execution and evaluation data, including:

- token usage;
- response latency;
- evaluation scores; and
- query-level traces and outcomes.

The dashboard should support investigation from aggregate results down to the individual query and retrieved context.

## 5. Evaluation Metrics: The RAG Triad

The evaluation system implements three complementary metrics.

### Faithfulness / Groundedness

Measures the factual consistency between the generated answer and the retrieved context. It checks whether the answer stays supported by the available evidence without inventing facts.

A higher faithfulness score indicates that the LLM is less likely to hallucinate or introduce unsupported claims.

### Answer Relevancy

Measures whether the generated answer addresses the user's question directly and appropriately.

### Context Relevance / Precision

Measures whether the retrieval system returned documents or chunks that matter for the specific query.

Together, these metrics help distinguish a generation problem from a retrieval problem:

- low faithfulness suggests unsupported or hallucinated content;
- low answer relevancy suggests the response did not answer the question; and
- low context relevance suggests the retriever found poor evidence.

## 6. Functional Requirements

### FR-1: Data Ingestion

The system must accept a PDF document, split its text into chunks, and generate vector embeddings for storage in a searchable vector database.

### FR-2: Test Set Generation

The system must automatically produce a structured dataset containing at least:

- `Query`;
- `Ground-Truth Answer`; and
- `Source Context`.

The generator should produce approximately 50-100 synthetic test questions, including edge cases, from the source document.

### FR-3: End-to-End Execution

The system must provide a batch mechanism that feeds every generated `Query` to the Target RAG and stores the corresponding `Actual Output`.

End-to-end evaluation must exercise the full pipeline rather than evaluating isolated model calls only.

### FR-4: Scoring and Assessment

The evaluation framework must compare `Actual Output` with both `Source Context` and `Ground-Truth Answer`.

For every test case, it must output numerical scores from `0.0` to `1.0` for at least:

- Faithfulness; and
- Answer Relevancy.

Context Relevance should also be recorded when supported by the selected evaluation framework.

### FR-5: Telemetry Logging

The system must log the following for every test run and make the data available through a centralized observability dashboard:

- token count;
- response latency; and
- final evaluation scores.

Query-level traces should retain enough information to investigate failures, including the query, retrieved context, actual output, and metric results.

## 7. Success Criteria

### Pipeline Automation

A user can trigger a single Python script that:

1. generates the synthetic test set;
2. runs all generated queries against the Target RAG;
3. grades the outputs; and
4. generates a report without manual intervention.

### Metric Calibration

The automated LLM judge aligns with human grading expectations on a random sample of 15-20 test cases.

### Actionable Reporting

The final dashboard clearly identifies which test queries failed because of:

- hallucinations or unsupported claims, reflected by low Faithfulness; or
- poor document retrieval, reflected by low Context Relevance.

This classification must enable targeted improvements to indexing, chunking, retrieval, prompting, or generation.

## 8. Delivery Relationship to Current Architecture

The current architecture document defines the initial foundation:

- Phase 1: project scaffolding, configuration, dependency installation, and setup verification.
- Phase 2: PDF ingestion, ChromaDB indexing, and the single-query Target RAG.

The synthetic data generator, batch runner, evaluation engine, full observability scoring, calibration workflow, and final reporting are subsequent phases built on that foundation. They remain out of the current Phase 1-2 implementation scope until the baseline Target RAG is verified.
