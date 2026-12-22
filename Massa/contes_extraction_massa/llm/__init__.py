from app_config import settings
from .base import LLM_REGISTRY, BaseLLM
from . import openai_compat  # noqa: F401


def build_llm() -> BaseLLM:
    if settings.llm_backend not in LLM_REGISTRY:
        raise ValueError(f"Backend LLM inconnu: {settings.llm_backend} ({list(LLM_REGISTRY)})")
    return LLM_REGISTRY[settings.llm_backend]()
