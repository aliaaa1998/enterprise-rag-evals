from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class EvalRunRequest(BaseModel):
    dataset_path: str = "examples/evals/golden_dataset.jsonl"


class EvalRunResponse(BaseModel):
    run_id: UUID
    status: str
    dataset_path: str


class EvalRunOut(BaseModel):
    id: UUID
    status: str
    dataset_path: str
    metrics_json: dict
    report_path: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
