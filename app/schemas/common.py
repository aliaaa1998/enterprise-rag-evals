from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class DocumentChunkMetadata(BaseModel):
    chunk_id: UUID
    document_id: UUID
    title: str
    source_filename: str
    chunk_index: int
    page_number: int | None = None
    score: float | None = None


class Citation(BaseModel):
    citation_id: int = Field(ge=1)
    chunk_id: UUID
    snippet: str
    source: DocumentChunkMetadata


class DocumentOut(BaseModel):
    id: UUID
    title: str
    source_filename: str
    metadata_json: dict
    created_at: datetime
    ingested_at: datetime

    model_config = {"from_attributes": True}
