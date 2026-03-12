from pydantic import BaseModel, Field

from app.schemas.common import Citation, DocumentChunkMetadata


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class UsageStats(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class QueryResponse(BaseModel):
    request_id: str
    answer: str
    citations: list[Citation]
    retrieved_chunks: list[DocumentChunkMetadata]
    latency_ms: int
    model: str
    usage: UsageStats
    estimated_cost_usd: float
