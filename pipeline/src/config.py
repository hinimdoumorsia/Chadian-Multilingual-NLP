"""
src/config.py
--------------
Construit la configuration des providers Groq à partir des variables
d'environnement (fichier .env), pour éviter d'avoir des clés API en
clair dans un fichier de config partagé/versionné.

Cherche GROQ_API_KEY_1, GROQ_API_KEY_2, ... dans l'environnement et
construit un provider par clé trouvée (utilisées en round-robin par
le ProviderPool).
"""

import os

DEFAULT_MODEL = "llama-3.3-70b-versatile"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def load_providers_from_env(model=DEFAULT_MODEL):
    providers = []
    i = 1
    while True:
        key = os.environ.get(f"GROQ_API_KEY_{i}")
        if not key:
            break
        providers.append({
            "name": f"groq-{i}",
            "enabled": True,
            "base_url": GROQ_BASE_URL,
            "api_key": key,
            "model": model,
        })
        i += 1

    if not providers:
        raise RuntimeError(
            "Aucune clé GROQ_API_KEY_n trouvée dans l'environnement. "
            "Vérifie ton fichier .env (voir .env.example)."
        )
    return providers


def load_settings():
    return {
        "max_retries_per_provider": 2,
        "timeout_seconds": 60,
        "requests_per_minute_per_key": 28,
    }
