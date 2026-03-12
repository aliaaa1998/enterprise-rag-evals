from app.core.config import get_settings
from app.db.session import SessionLocal
from app.evals.runner import EvalRunner
from app.rag.pipeline import RAGPipeline
from app.services.openai_service import OpenAIService


def main() -> None:
    settings = get_settings()
    with SessionLocal() as db:
        runner = EvalRunner(RAGPipeline(settings, OpenAIService(settings)))
        run = runner.run(db, settings.eval_dataset_path)
        print(f"Completed eval run {run.id} -> {run.report_path}")


if __name__ == "__main__":
    main()
