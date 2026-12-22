from abc import ABC, abstractmethod

LLM_REGISTRY = {}


def register_llm(name):
    def deco(cls):
        LLM_REGISTRY[name] = cls
        cls.name = name
        return cls
    return deco


class BaseLLM(ABC):
    name = "base"

    @abstractmethod
    def generate(self, system: str, user: str, max_new_tokens: int = None) -> str: ...

    def health(self) -> bool:
        return True
