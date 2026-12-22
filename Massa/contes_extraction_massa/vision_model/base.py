from abc import ABC, abstractmethod
from PIL import Image

VISION_REGISTRY = {}


def register_vision(name):
    def deco(cls):
        VISION_REGISTRY[name] = cls
        cls.name = name
        return cls
    return deco


class BaseVisionModel(ABC):
    name = "base"

    @abstractmethod
    def extract(self, image: Image.Image, task: str = None) -> str:
        """Retourne le texte reconnu dans l'image."""

    def health(self) -> bool:
        return True
