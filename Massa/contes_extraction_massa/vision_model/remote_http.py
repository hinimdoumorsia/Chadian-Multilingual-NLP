import base64
import io
import re

import requests
from PIL import Image

from app_config import settings, groq_post, groq_health
from .base import BaseVisionModel, register_vision

PROMPT_TABLE = (
    "Transcris fidèlement ce document. Il contient un tableau à deux colonnes : "
    "texte en massa à gauche, traduction française à droite. "
    "Écris exactement une ligne de sortie par ligne du tableau, au format : massa | français. "
    "Conserve à l'identique tous les caractères spéciaux (ŋ, ɗ, ɓ, ƴ, ʼ, apostrophes, accents, "
    "numéros de notes en exposant). Ne traduis pas, ne corrige pas, n'ajoute aucun commentaire. "
    "Si un passage est illisible, écris [illisible]. "
    "Les notes de bas de page éventuelles viennent après une ligne contenant seulement ---."
)
PROMPT_OCR = "Transcris tout le texte visible, ligne par ligne, sans commentaire ni traduction."


def _headers():
    h = {}
    if settings.kaggle_api_key:
        h["Authorization"] = f"Bearer {settings.kaggle_api_key}"
    return h


@register_vision("remote_http")
class RemoteHTTPVision(BaseVisionModel):
    """Client Vision : serveur Kaggle (POST image -> {"text": ...}) ou Groq si PROVIDER=groq."""

    def _resize(self, image: Image.Image) -> Image.Image:
        m = settings.vision_max_side
        w, h = image.size
        if max(w, h) > m:
            r = m / max(w, h)
            image = image.resize((int(w * r), int(h * r)), Image.LANCZOS)
        return image

    def _extract_groq(self, image: Image.Image, task: str = None) -> str:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=92)
        b64 = base64.b64encode(buf.getvalue()).decode()
        prompt = PROMPT_OCR if (task or settings.vision_task) == "ocr" else PROMPT_TABLE
        payload = {
            "model": settings.groq_vision_model,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
            ]}],
            "temperature": 0,
            "max_completion_tokens": 8192,
        }
        if settings.groq_reasoning_effort:
            payload["reasoning_effort"] = settings.groq_reasoning_effort
        data = groq_post(payload)
        out = data["choices"][0]["message"].get("content") or ""
        return re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip()

    def extract(self, image: Image.Image, task: str = None) -> str:
        image = self._resize(image.convert("RGB"))
        if settings.provider == "groq":
            return self._extract_groq(image, task)
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        buf.seek(0)
        r = requests.post(
            settings.vision_api_url + settings.vision_endpoint,
            headers=_headers(),
            files={"file": ("page.png", buf, "image/png")},
            data={"task": task or settings.vision_task},
            timeout=settings.vision_timeout,
        )
        r.raise_for_status()
        return r.json()["text"]

    def health(self) -> bool:
        if settings.provider == "groq":
            return groq_health()
        try:
            return bool(requests.get(settings.vision_api_url + "/health", timeout=10).json().get("ready"))
        except Exception:  # noqa: BLE001
            return False