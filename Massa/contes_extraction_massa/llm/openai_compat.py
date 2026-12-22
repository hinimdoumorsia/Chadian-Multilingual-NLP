import re

import requests

from app_config import settings, groq_post, groq_health
from .base import BaseLLM, register_llm


def _headers():
    h = {}
    if settings.kaggle_api_key:
        h["Authorization"] = f"Bearer {settings.kaggle_api_key}"
    return h


@register_llm("openai_compatible")
class OpenAICompatLLM(BaseLLM):
    """Client pour toute API OpenAI-compatible : le serveur Kaggle, vLLM, Ollama, etc.
    Si PROVIDER=groq : appelle Groq avec rotation automatique des clés.
    Changer de modèle = changer LLM_MODEL_ID / GROQ_LLM_MODEL, sans toucher au code."""

    def _generate_groq(self, system, user, max_new_tokens=None):
        payload = {
            "model": settings.groq_llm_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_completion_tokens": max_new_tokens or settings.llm_max_new_tokens,
            "temperature": 0,
        }
        if settings.groq_reasoning_effort:
            payload["reasoning_effort"] = settings.groq_reasoning_effort
        data = groq_post(payload)
        res = data["choices"][0]["message"].get("content") or ""
        return re.sub(r"<think>.*?</think>", "", res, flags=re.S).strip()

    def generate(self, system, user, max_new_tokens=None):
        if settings.provider == "groq":
            return self._generate_groq(system, user, max_new_tokens)
        payload = {
            "model": settings.llm_model_id,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_new_tokens or settings.llm_max_new_tokens,
            "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        r = requests.post(settings.llm_api_url + "/v1/chat/completions", json=payload,
                          headers=_headers(), timeout=settings.llm_timeout)
        r.raise_for_status()
        res = r.json()["choices"][0]["message"]["content"]
        return re.sub(r"<think>.*?</think>", "", res, flags=re.S).strip()

    def health(self) -> bool:
        if settings.provider == "groq":
            return groq_health()
        try:
            return bool(requests.get(settings.llm_api_url + "/health", timeout=10).json().get("ready"))
        except Exception:  # noqa: BLE001
            return False