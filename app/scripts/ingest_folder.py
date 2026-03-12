from pathlib import Path

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.ingestion import IngestionService
from app.services.openai_service import OpenAIService


def main() -> None:
    settings = get_settings()
    folder = Path("examples/docs")
    service = IngestionService(OpenAIService(settings), settings.chunk_size, settings.chunk_overlap)
    with SessionLocal() as db:
        for file_path in sorted(folder.iterdir()):
            if file_path.suffix.lower() in {".txt", ".md", ".pdf"}:
                service.ingest_file(db, file_path)
                print(f"Ingested {file_path.name}")


if __name__ == "__main__":
    main()
