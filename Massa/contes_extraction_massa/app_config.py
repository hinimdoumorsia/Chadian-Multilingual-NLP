import os
import time

import requests

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except ImportError:
    pass


def _e(key, default=""):
    return os.getenv(key, default)


class Settings:
    def __init__(self):
        # ---- Fournisseur : "kaggle" (défaut) ou "groq" ----
        self.provider = _e("PROVIDER", "kaggle").lower()

        # ---- Serveur de modèles (notebook Kaggle) ----
        self.kaggle_api_url = _e("KAGGLE_API_URL").rstrip("/")
        self.kaggle_api_key = _e("KAGGLE_API_KEY")

        # ---- Groq (plusieurs clés séparées par des virgules) ----
        self.groq_api_keys = [k.strip() for k in _e("GROQ_API_KEYS").split(",") if k.strip()]
        self.groq_vision_model = _e("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")
        self.groq_llm_model = _e("GROQ_LLM_MODEL", "qwen/qwen3.8-27b")
        self.groq_reasoning_effort = _e("GROQ_REASONING_EFFORT")   # facultatif
        self.groq_timeout = int(_e("GROQ_TIMEOUT", "120"))
        self.groq_max_attempts = int(_e("GROQ_MAX_ATTEMPTS", "8"))
        self.groq_max_wait = int(_e("GROQ_MAX_WAIT", "90"))

        # ---- Vision ----
        self.vision_backend = _e("VISION_BACKEND", "remote_http")
        self.vision_api_url = (_e("VISION_API_URL") or self.kaggle_api_url).rstrip("/")
        self.vision_endpoint = _e("VISION_ENDPOINT", "/vision/ocr")
        self.vision_task = _e("VISION_TASK", "table")          # ocr | table
        self.vision_max_side = int(_e("VISION_MAX_SIDE", "1800"))
        self.vision_timeout = int(_e("VISION_TIMEOUT", "900"))

        # ---- LLM ----
        self.llm_backend = _e("LLM_BACKEND", "openai_compatible")
        self.llm_api_url = (_e("LLM_API_URL") or self.kaggle_api_url).rstrip("/")
        self.llm_model_id = _e("LLM_MODEL_ID", "Qwen/Qwen3-8B")
        self.llm_max_new_tokens = int(_e("LLM_MAX_NEW_TOKENS", "4096"))
        self.llm_timeout = int(_e("LLM_TIMEOUT", "1800"))

        # ---- API locale ----
        self.local_api_key = _e("LOCAL_API_KEY")
        self.pdf_dpi = int(_e("PDF_DPI", "200"))

        self.root = os.path.dirname(os.path.abspath(__file__))
        self.prompt_dir = os.path.join(self.root, "prompt")


settings = Settings()


# ----------------------------- Groq : rotation des clés -----------------------------
GROQ_API = "https://api.groq.com/openai/v1"


class GroqKeyPool:
    """Utilise la 1re clé disponible ; passe à la suivante si invalide (401/403) ou limitée (429)."""

    def __init__(self, keys):
        if not keys:
            raise RuntimeError("Aucune clé Groq : renseignez GROQ_API_KEYS dans le .env")
        self.keys = keys
        self.dead = set()   # clés invalides
        self.until = {}     # clé -> timestamp de fin de pause (429)

    def _pick(self):
        while True:
            now = time.time()
            alive = [k for k in self.keys if k not in self.dead]
            if not alive:
                raise RuntimeError("Toutes les clés Groq sont invalides (401/403)")
            for k in alive:
                if self.until.get(k, 0) <= now:
                    return k
            wait = min(self.until[k] for k in alive) - now
            if wait > settings.groq_max_wait:
                raise RuntimeError(f"Toutes les clés Groq sont limitées (429). Prochaine disponible dans {int(wait)} s")
            time.sleep(wait + 1)

    def post(self, payload):
        last = "aucune tentative"
        for _ in range(settings.groq_max_attempts):
            key = self._pick()
            n = self.keys.index(key) + 1
            try:
                r = requests.post(f"{GROQ_API}/chat/completions",
                                  headers={"Authorization": f"Bearer {key}"},
                                  json=payload, timeout=settings.groq_timeout)
            except requests.RequestException as e:
                last = f"réseau: {e}"
                time.sleep(2)
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code in (401, 403):
                self.dead.add(key)
                last = f"clé n°{n} invalide ({r.status_code})"
                print(f"[groq] {last} -> clé suivante", flush=True)
                continue
            if r.status_code == 429:
                wait = float(r.headers.get("retry-after", 30))
                self.until[key] = time.time() + wait
                last = f"clé n°{n} limitée (429), pause {wait:.0f} s"
                print(f"[groq] {last} -> clé suivante", flush=True)
                continue
            if r.status_code >= 500:
                last = f"erreur serveur Groq {r.status_code}"
                time.sleep(2)
                continue
            raise RuntimeError(f"Groq {r.status_code}: {r.text[:300]}")
        raise RuntimeError(f"Groq : échec après {settings.groq_max_attempts} tentatives ({last})")


_pool = None


def groq_post(payload: dict) -> dict:
    """Envoie une requête chat/completions avec rotation automatique des clés."""
    global _pool
    if _pool is None:
        _pool = GroqKeyPool(settings.groq_api_keys)
    return _pool.post(payload)


def groq_health() -> bool:
    """Vérifie seulement qu'une clé est acceptée, pas que l'inférence fonctionne."""
    try:
        for k in settings.groq_api_keys:
            r = requests.get(f"{GROQ_API}/models", headers={"Authorization": f"Bearer {k}"}, timeout=10)
            if r.status_code == 200:
                return True
    except Exception:  # noqa: BLE001
        pass
    return False