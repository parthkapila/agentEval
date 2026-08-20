"""The baseline Target RAG application under evaluation."""

from dataclasses import dataclass
import time

from langchain_core.prompts import ChatPromptTemplate

from src.ingestion.indexer import get_retriever
from src.models.gemini import get_llm


GROUNDED_SYSTEM_PROMPT = (
    "Answer using only the provided context. "
    "If the answer is not in the context, say you don't know."
)


@dataclass
class RAGResponse:
    query: str
    actual_output: str
    retrieved_contexts: list[str]
    latency_ms: float
    trace_id: str | None


class TargetRAG:
    """Run a query against the indexed knowledge base."""

    def __init__(self) -> None:
        self.retriever = get_retriever()
        self.llm = get_llm()
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", GROUNDED_SYSTEM_PROMPT),
                ("human", "Context:\n{context}\n\nQuestion: {question}"),
            ]
        )

    def _get_langfuse_handler(self):
        from langfuse.langchain import CallbackHandler
        from src.config import settings

        if not (
            settings.langfuse_public_key.strip()
            and settings.langfuse_secret_key.strip()
        ):
            return None
        return CallbackHandler()

    def query(self, query: str) -> RAGResponse:
        """Retrieve context and generate one grounded answer."""
        if not query.strip():
            raise ValueError("Query must not be empty.")

        started_at = time.perf_counter()
        documents = self.retriever.invoke(query)
        contexts = [document.page_content for document in documents]
        context = "\n\n---\n\n".join(contexts)
        messages = self.prompt.invoke({"context": context, "question": query})

        callback_handler = self._get_langfuse_handler()
        invoke_config = {"callbacks": [callback_handler]} if callback_handler else {}
        response = self.llm.invoke(messages, config=invoke_config)
        actual_output = response.content
        if not isinstance(actual_output, str):
            actual_output = "".join(str(part) for part in actual_output)

        return RAGResponse(
            query=query,
            actual_output=actual_output,
            retrieved_contexts=contexts,
            latency_ms=(time.perf_counter() - started_at) * 1000,
            trace_id=getattr(callback_handler, "trace_id", None),
        )
