# enterprise-rag-evals

Production-style backend reference implementation for **enterprise Retrieval-Augmented Generation (RAG)** with **built-in local evaluation**.

## Why this project matters
Enterprise AI systems are only valuable when they are grounded, testable, and operationally maintainable. This repository demonstrates practical engineering patterns for retrieval quality, answer grounding, API ergonomics, and repeatable evaluation in one runnable stack.

## Key features
- FastAPI backend with versioned REST API (`/api/v1/...`)
- PostgreSQL 16 + pgvector for vector search
- Document ingestion for `.txt`, `.md`, `.pdf`
- OpenAI embeddings + OpenAI Responses API for grounded answer generation
- Citation-rich query responses with chunk metadata
- Evaluation harness over JSONL golden dataset with aggregate and per-case metrics
- Results persisted in DB and exported to `artifacts/evals/<timestamp>/`
- Dockerized local environment, Alembic migrations, CI, linting, tests

## Architecture overview
- **API layer**: Request validation, response contracts, error handling
- **Service layer**: Ingestion, OpenAI integration, RAG orchestration, eval runner
- **Persistence layer**: SQLAlchemy models + Alembic migration lifecycle
- **Evaluation layer**: Local offline workflow with machine- and human-readable reports

```mermaid
flowchart LR
  U[User / Client] --> API[FastAPI API]
  API --> ING[Ingestion Service]
  API --> RAG[RAG Pipeline]
  API --> EV[Eval Runner]
  ING --> OA1[OpenAI Embeddings]
  RAG --> OA2[OpenAI Embeddings]
  RAG --> OA3[OpenAI Responses API]
  ING --> DB[(PostgreSQL + pgvector)]
  RAG --> DB
  EV --> DB
  EV --> ART[artifacts/evals/*]
```

## Repository structure
```text
app/
  api/v1/routes.py
  core/{config.py,logging.py}
  db/{base.py,session.py}
  models/entities.py
  schemas/
  services/{ingestion.py,chunking.py,openai_service.py}
  rag/{retriever.py,pipeline.py}
  evals/runner.py
  scripts/{ingest_folder.py,run_evals.py}
alembic/
examples/
  docs/
  evals/golden_dataset.jsonl
tests/
.github/workflows/ci.yml
```

## Prerequisites
- Docker + Docker Compose
- OpenAI API key

## Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | (empty) | OpenAI authentication |
| `OPENAI_MODEL` | `gpt-4.1-mini` | Generation model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `DATABASE_URL` | postgres compose URL | SQLAlchemy connection |
| `APP_ENV` | `development` | Environment mode |
| `LOG_LEVEL` | `INFO` | Structured log level |
| `CHUNK_SIZE` | `700` | Chunk size in chars |
| `CHUNK_OVERLAP` | `120` | Chunk overlap |
| `TOP_K` | `5` | Retrieval top-k |
| `MAX_CONTEXT_CHUNKS` | `6` | Prompt context cap |

## Quickstart (Docker)
```bash
git clone <repo-url>
cd enterprise-rag-evals
cp .env.example .env
# add OPENAI_API_KEY in .env
docker compose up --build
```
Open docs: `http://localhost:8000/docs`

## Ingest sample documents
```bash
docker compose exec api python -m app.scripts.ingest_folder
```

## Query the system
```bash
curl -sX POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question":"How many PTO days do full-time employees get?"}'
```

## Run evals
```bash
docker compose exec api python -m app.scripts.run_evals
```

## API endpoint overview
- `GET /api/v1/healthz`
- `GET /api/v1/readyz`
- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `GET /api/v1/documents/{document_id}`
- `POST /api/v1/query`
- `POST /api/v1/evals/run`
- `GET /api/v1/evals`
- `GET /api/v1/evals/{run_id}`

## curl examples
Upload document:
```bash
curl -sX POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@examples/docs/pto_policy.md"
```

Ask a question:
```bash
curl -sX POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the approval threshold for out-of-policy spend?"}'
```

Trigger eval run:
```bash
curl -sX POST http://localhost:8000/api/v1/evals/run \
  -H "Content-Type: application/json" \
  -d '{"dataset_path":"examples/evals/golden_dataset.jsonl"}'
```

Example query response:
```json
{
  "request_id": "6bcb3fce-6ce0-4c36-af35-e61a9f49d53a",
  "answer": "Full-time employees receive 20 PTO days annually [1].",
  "citations": [{"citation_id": 1, "chunk_id": "...", "snippet": "..."}],
  "retrieved_chunks": [{"document_id": "...", "title": "pto_policy"}],
  "latency_ms": 842,
  "model": "gpt-4.1-mini",
  "usage": {"prompt_tokens": 590, "completion_tokens": 68, "total_tokens": 658},
  "estimated_cost_usd": 0.000128
}
```

Example eval JSONL row:
```json
{"id":"q-01","question":"How much PTO do full-time employees get?","reference_answer":"20 days","expected_sources":["pto_policy.md"],"expected_doc_ids":[],"metadata":{"topic":"pto"}}
```

## Local development (without Docker)
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
alembic upgrade head
uvicorn app.main:app --reload
```

## Testing and linting
```bash
pytest -q
ruff check .
ruff format .
```

## Troubleshooting
- `readyz` failing: ensure Postgres is healthy and migrations ran.
- `OPENAI_API_KEY` missing: ingestion/query/evals requiring embeddings/generation will fail.
- No retrieval signal: verify documents were ingested and chunk counts are non-zero.

## Design decisions and trade-offs
- Chose direct OpenAI SDK usage instead of orchestration frameworks to keep behavior explicit.
- Chose SQL-first schema design for inspectability and operational simplicity.
- Eval metrics include heuristic + model-driven dimensions; this balances speed and practicality.

## Limitations
- Basic chunking strategy (character window) is intentionally simple.
- LLM-as-judge is lightweight and can be extended.
- Citation parsing is prompt-structure based rather than strict tool-calling schema.

## Roadmap
- Async background jobs for ingestion/eval
- richer citation precision and chunk-level relevance metrics
- optional reranking stage
- tenant isolation and RBAC

## Security / privacy note
This project is for local/dev demonstration. Do not ingest confidential production data without adding secret management, encryption at rest, access controls, and audit logging.

## License
MIT.
