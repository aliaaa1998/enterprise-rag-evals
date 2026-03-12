from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_openai_service
from app.core.config import Settings
from app.db.session import get_db
from app.evals.runner import EvalRunner
from app.models.entities import Document, EvalRun
from app.rag.pipeline import RAGPipeline
from app.schemas.common import DocumentOut, HealthResponse
from app.schemas.evals import EvalRunOut, EvalRunRequest, EvalRunResponse
from app.schemas.query import QueryRequest, QueryResponse
from app.services.ingestion import IngestionService
from app.services.openai_service import OpenAIService

router = APIRouter(prefix="/api/v1", tags=["v1"])


@router.get("/healthz", response_model=HealthResponse, tags=["system"])
def healthz() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/readyz", response_model=HealthResponse, tags=["system"])
def readyz(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(status="ready")


@router.post("/documents/upload", response_model=DocumentOut)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    openai_service: OpenAIService = Depends(get_openai_service),
) -> DocumentOut:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".txt", ".md", ".pdf"}:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    target = Path("/tmp") / (file.filename or "uploaded.txt")
    target.write_bytes(file.file.read())
    service = IngestionService(openai_service, settings.chunk_size, settings.chunk_overlap)
    document = service.ingest_file(db, target)
    return DocumentOut.model_validate(document)


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[DocumentOut]:
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [DocumentOut.model_validate(d) for d in docs]


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: UUID, db: Session = Depends(get_db)) -> DocumentOut:
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentOut.model_validate(doc)


@router.post("/query", response_model=QueryResponse)
def query(
    payload: QueryRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    openai_service: OpenAIService = Depends(get_openai_service),
) -> QueryResponse:
    pipeline = RAGPipeline(settings, openai_service)
    return pipeline.answer(db, payload.question, payload.top_k)


@router.post("/evals/run", response_model=EvalRunResponse)
def run_eval(
    payload: EvalRunRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    openai_service: OpenAIService = Depends(get_openai_service),
) -> EvalRunResponse:
    runner = EvalRunner(RAGPipeline(settings, openai_service))
    run = runner.run(db, payload.dataset_path)
    return EvalRunResponse(run_id=run.id, status=run.status, dataset_path=run.dataset_path)


@router.get("/evals", response_model=list[EvalRunOut])
def list_evals(db: Session = Depends(get_db)) -> list[EvalRunOut]:
    runs = db.query(EvalRun).order_by(EvalRun.created_at.desc()).all()
    return [EvalRunOut.model_validate(r) for r in runs]


@router.get("/evals/{run_id}", response_model=EvalRunOut)
def get_eval(run_id: UUID, db: Session = Depends(get_db)) -> EvalRunOut:
    run = db.get(EvalRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Eval run not found")
    return EvalRunOut.model_validate(run)
