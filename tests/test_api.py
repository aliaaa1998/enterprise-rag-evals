from fastapi.testclient import TestClient

from app.main import app


class FakeOpenAIService:
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * 1536 for _ in texts]

    def generate_grounded_answer(self, prompt: str) -> dict:
        return {
            "text": "Insufficient evidence in context [1]",
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }


def test_healthz() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
