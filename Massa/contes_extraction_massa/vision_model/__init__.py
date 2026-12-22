from app_config import settings
from .base import VISION_REGISTRY, BaseVisionModel
from . import remote_http  # noqa: F401  (enregistre le backend)


def build_vision_model() -> BaseVisionModel:
    if settings.vision_backend not in VISION_REGISTRY:
        raise ValueError(f"Backend vision inconnu: {settings.vision_backend} ({list(VISION_REGISTRY)})")
    return VISION_REGISTRY[settings.vision_backend]()
