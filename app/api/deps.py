from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.openai_service import OpenAIService


def get_app_settings() -> Settings:
    return get_settings()


def get_openai_service(settings: Settings = Depends(get_app_settings)) -> OpenAIService:
    return OpenAIService(settings)
