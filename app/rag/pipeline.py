import time
import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.rag.retriever import search_chunks
from app.schemas.common import Citation, DocumentChunkMetadata
from app.schemas.query import QueryResponse, UsageStats
from app.services.openai_service import OpenAIService


class RAGPipeline:
    def __init__(self, settings: Settings, openai_service: OpenAIService):
        self.settings = settings
        self.openai_service = openai_service

    def _build_prompt(self, question: str, chunks: list[dict]) -> str:
        context = []
        for idx, chunk in enumerate(chunks, start=1):
            context.append(f"[{idx}] {chunk['source_filename']} | {chunk['content']}")
        joined = "\n\n".join(context)
        return (
            "You are a strict enterprise assistant. Answer only using supplied context. "
            "If evidence is insufficient, say so explicitly. Include citations like [1].\n\n"
            f"Question: {question}\n\nContext:\n{joined}"
        )

    def answer(self, db: Session, question: str, top_k: int | None = None) -> QueryResponse:
        started = time.perf_counter()
        effective_top_k = top_k or self.settings.top_k
        query_vector = self.openai_service.embed_texts([question])[0]
        chunks = search_chunks(db, query_vector, effective_top_k)
        prompt = self._build_prompt(question, chunks)
        generated = self.openai_service.generate_grounded_answer(prompt)
        latency_ms = int((time.perf_counter() - started) * 1000)
        usage = generated["usage"]
        cost = usage["prompt_tokens"] * 0.00000015 + usage["completion_tokens"] * 0.0000006

        citations: list[Citation] = []
        retrieved: list[DocumentChunkMetadata] = []
        for idx, row in enumerate(chunks, start=1):
            meta = DocumentChunkMetadata(
                chunk_id=row["chunk_id"],
                document_id=row["document_id"],
                title=row["title"],
                source_filename=row["source_filename"],
                chunk_index=row["chunk_index"],
                page_number=row["page_number"],
                score=1 - float(row["distance"]),
            )
            retrieved.append(meta)
            citations.append(
                Citation(
                    citation_id=idx,
                    chunk_id=row["chunk_id"],
                    snippet=row["content"][:220],
                    source=meta,
                )
            )

        return QueryResponse(
            request_id=str(uuid.uuid4()),
            answer=generated["text"],
            citations=citations,
            retrieved_chunks=retrieved,
            latency_ms=latency_ms,
            model=self.settings.openai_model,
            usage=UsageStats(**usage),
            estimated_cost_usd=round(cost, 6),
        )
