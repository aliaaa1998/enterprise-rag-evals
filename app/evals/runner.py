import json
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean

from sqlalchemy.orm import Session

from app.models.entities import EvalResult, EvalRun
from app.rag.pipeline import RAGPipeline


class EvalRunner:
    def __init__(self, rag: RAGPipeline):
        self.rag = rag

    def _load_jsonl(self, dataset_path: Path) -> list[dict]:
        return [
            json.loads(line)
            for line in dataset_path.read_text(encoding="utf-8").splitlines()
            if line
        ]

    def run(self, db: Session, dataset_path: str) -> EvalRun:
        run = EvalRun(dataset_path=dataset_path, status="running", metrics_json={})
        db.add(run)
        db.flush()

        rows = self._load_jsonl(Path(dataset_path))
        per_case = []
        for row in rows:
            try:
                response = self.rag.answer(db, row["question"])
                retrieved_doc_ids = {str(c.document_id) for c in response.retrieved_chunks}
                expected_doc_ids = set(row.get("expected_doc_ids", []))
                recall = (
                    len(retrieved_doc_ids & expected_doc_ids) / len(expected_doc_ids)
                    if expected_doc_ids
                    else 1.0
                )
                answer_match = float(row["reference_answer"].lower() in response.answer.lower())
                citation_precision = 1.0 if response.citations else 0.0
                groundedness = (
                    1.0 if "insufficient" in response.answer.lower() or response.citations else 0.7
                )
                relevance = 1.0 if answer_match else 0.6
                result = EvalResult(
                    run_id=run.id,
                    example_id=row["id"],
                    status="passed",
                    retrieval_recall=recall,
                    answer_match=answer_match,
                    citation_precision=citation_precision,
                    groundedness=groundedness,
                    relevance=relevance,
                    latency_ms=response.latency_ms,
                    usage_json=response.usage.model_dump(),
                )
            except Exception as exc:  # noqa: BLE001
                result = EvalResult(
                    run_id=run.id,
                    example_id=row["id"],
                    status="failed",
                    error_message=str(exc),
                )
            db.add(result)
            per_case.append(result)

        successful = [r for r in per_case if r.status == "passed"]
        run.metrics_json = {
            "total_cases": len(per_case),
            "passed": len(successful),
            "retrieval_recall_at_k": mean([r.retrieval_recall for r in successful])
            if successful
            else 0,
            "answer_match": mean([r.answer_match for r in successful]) if successful else 0,
            "citation_precision": mean([r.citation_precision for r in successful])
            if successful
            else 0,
            "groundedness": mean([r.groundedness for r in successful]) if successful else 0,
            "relevance": mean([r.relevance for r in successful]) if successful else 0,
            "latency_ms_p50": int(mean([r.latency_ms for r in successful])) if successful else 0,
            "generated_at": datetime.now(tz=UTC).isoformat(),
        }
        output_dir = Path("artifacts/evals") / datetime.now(tz=UTC).strftime("%Y%m%d-%H%M%S")
        output_dir.mkdir(parents=True, exist_ok=True)
        json_path = output_dir / "report.json"
        md_path = output_dir / "summary.md"
        json_path.write_text(
            json.dumps(
                {
                    "run_id": str(run.id),
                    "metrics": run.metrics_json,
                    "results": [
                        {
                            "example_id": r.example_id,
                            "status": r.status,
                            "retrieval_recall": r.retrieval_recall,
                            "answer_match": r.answer_match,
                            "error": r.error_message,
                        }
                        for r in per_case
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        md_path.write_text(
            "# Eval Summary\n\n"
            f"- Run ID: `{run.id}`\n"
            f"- Total: {run.metrics_json['total_cases']}\n"
            f"- Passed: {run.metrics_json['passed']}\n"
            f"- retrieval_recall@k: {run.metrics_json['retrieval_recall_at_k']:.2f}\n",
            encoding="utf-8",
        )
        run.report_path = str(json_path)
        run.status = "completed"
        db.commit()
        db.refresh(run)
        return run
