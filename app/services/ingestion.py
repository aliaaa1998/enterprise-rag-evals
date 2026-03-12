from pathlib import Path

from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models.entities import Chunk, Document
from app.services.chunking import normalize_text, split_text
from app.services.openai_service import OpenAIService


class IngestionService:
    def __init__(self, openai_service: OpenAIService, chunk_size: int, chunk_overlap: int):
        self.openai_service = openai_service
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _read_content(self, file_path: Path) -> tuple[str, list[int | None]]:
        suffix = file_path.suffix.lower()
        if suffix in {".txt", ".md"}:
            return file_path.read_text(encoding="utf-8"), [None]
        if suffix == ".pdf":
            reader = PdfReader(str(file_path))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages), [i + 1 for i in range(len(pages))]
        raise ValueError(f"Unsupported file type: {suffix}")

    def ingest_file(self, db: Session, file_path: Path) -> Document:
        content, pages = self._read_content(file_path)
        normalized = normalize_text(content)
        chunks = list(split_text(normalized, self.chunk_size, self.chunk_overlap))
        embeddings = self.openai_service.embed_texts(chunks)

        doc = Document(
            title=file_path.stem,
            source_filename=file_path.name,
            metadata_json={"path": str(file_path)},
        )
        db.add(doc)
        db.flush()

        for idx, (chunk_text, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            db.add(
                Chunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    page_number=pages[min(idx, len(pages) - 1)],
                    content=chunk_text,
                    embedding=embedding,
                    metadata_json={},
                )
            )
        db.commit()
        db.refresh(doc)
        return doc
