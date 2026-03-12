from fastapi import FastAPI

from app.api.v1.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)

app = FastAPI(title="Enterprise RAG Evals", version="0.1.0")
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"name": settings.app_name, "env": settings.app_env}
