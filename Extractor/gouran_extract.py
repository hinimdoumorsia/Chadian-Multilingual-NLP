#!/usr/bin/env python3
"""
Pipeline d'extraction : dictionnaire Gouran-Français-englais (PDF de 2 pages max)
    PDF  ->  OCR  ->  LLM Groq (structuration JSON)  ->  Excel (même nom que le PDF)

Colonnes de sortie :
    Gouran | French | English

Installation :
    pip install pymupdf pillow pytesseract groq openpyxl python-dotenv
    + Tesseract OCR installé sur la machine (avec les langues fra et eng)
        Ubuntu : sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng
        Windows: https://github.com/UB-Mannheim/tesseract/wiki

Clés API : fichier .env (GROQ_API_KEY_1 et GROQ_API_KEY_2), voir .env.example

Utilisation :
    python gouran_extract.py dict_Gouran-Français_003.pdf
    python gouran_extract.py mon.pdf --mode ocr        # OCR Tesseract forcé
    python gouran_extract.py mon.pdf --mode vision     # OCR via modèle vision Groq
    python gouran_extract.py mon.pdf --out ./autre_dossier   # (défaut : ./excel_file)
"""

import argparse
import base64
import io
import json
import os
import re
import sys
import unicodedata
import time
from pathlib import Path

import fitz  # PyMuPDF
from groq import Groq
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from PIL import Image

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
MAX_PAGES = 2
OUTPUT_DIRNAME = "excel_file"  # dossier de sortie par défaut (créé à côté du script)
# Modèles préférés (le premier réellement disponible sur tes clés est utilisé).
# Pour forcer un modèle : GROQ_MODEL=... et/ou GROQ_VISION_MODEL=... dans le .env
TEXT_MODEL_PREFS = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "qwen/qwen3.8-27b",
    "qwen/qwen3.6-27b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
]
VISION_MODEL_PREFS = [
    "qwen/qwen3.8-27b",
    "qwen/qwen3.6-27b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
]
LLM_MODEL = TEXT_MODEL_PREFS[0]      # remplacé au lancement par pick_models()
VISION_MODEL = VISION_MODEL_PREFS[0]  # idem
DPI = 300
CHUNK_CHARS = 4500
COLUMNS = ["Gouran", "French", "English"]

class GroqPool:
    """Plusieurs clés Groq : bascule sur la suivante en cas d'erreur (rate limit, quota...)."""

    def __init__(self, keys: list[str]):
        self.clients = [Groq(api_key=k) for k in keys]
        self.i = 0

    def rotate(self):
        if len(self.clients) > 1:
            self.i = (self.i + 1) % len(self.clients)
            print(f"  [clé Groq] bascule sur la clé n°{self.i + 1}/{len(self.clients)}")

    @property
    def chat(self):
        return self.clients[self.i].chat

    @property
    def models(self):
        return self.clients[self.i].models


def pick_models(pool: "GroqPool") -> tuple[str, str]:
    """Interroge Groq pour connaître les modèles disponibles et choisit les meilleurs."""
    try:
        available = {m.id for m in pool.models.list().data}
    except Exception as e:
        print(f"  [modèles] impossible de lister les modèles ({type(e).__name__}) -> valeurs par défaut")
        available = set()

    def choose(env_name: str, prefs: list[str], kind: str) -> str:
        forced = os.getenv(env_name, "").strip()
        if forced:
            return forced
        for m in prefs:
            if not available or m in available:
                return m
        if kind == "texte":  # aucun modèle préféré dispo : prend un modèle de chat quelconque
            others = sorted(
                m for m in available if not any(k in m.lower() for k in ("whisper", "tts", "guard", "embed", "orpheus"))
            )
            if others:
                print(f"  [modèles] aucun modèle préféré disponible, utilisation de {others[0]}")
                return others[0]
        sys.exit(
            f"[ERREUR] Aucun modèle {kind} adapté trouvé. Modèles disponibles : {sorted(available)}\n"
            f"Définis {env_name}=<id du modèle> dans le .env."
        )

    text_model = choose("GROQ_MODEL", TEXT_MODEL_PREFS, "texte")
    vision_model = os.getenv("GROQ_VISION_MODEL", "").strip() or next(
        (m for m in VISION_MODEL_PREFS if not available or m in available), VISION_MODEL_PREFS[0]
    )
    return text_model, vision_model


def load_keys() -> list[str]:
    """Lit GROQ_API_KEY_1, GROQ_API_KEY_2, ... (et GROQ_API_KEY en secours)."""
    keys = []
    for name in ("GROQ_API_KEY", "GROQ_API_KEY_1", "GROQ_API_KEY_2", "GROQ_API_KEY_3"):
        v = os.getenv(name, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys


POOL = None  # défini dans main()

SYSTEM_PROMPT = """Tu es un expert en lexicographie des langues africaines (langue gouran / daza-tedaga) \
et en structuration de dictionnaires bilingues.

On te donne le texte brut (issu d'un OCR ou d'un PDF) de 2 pages d'un dictionnaire Gouran-Français-Anglais, \
mis en page sur deux colonnes. Chaque entrée commence par un mot-vedette gouran (parfois plusieurs mots : \
"abba bu", "addi ru"), puis éventuellement une transcription phonétique entre crochets, une catégorie \
grammaticale (n, adj, adv, v3, interj, n.pr, (ar) = emprunt à l'arabe...), la traduction française, la \
traduction anglaise entre crochets [ ], parfois un exemple, des renvois "voir ..." et des formes \
dialectales "(Tudaga: ...)".

PRINCIPE FONDAMENTAL : tout mot gouran a sa traduction française juste après lui. Une entrée doit \
toujours aboutir à une VRAIE traduction ; ne jamais extraire du bruit.

TÂCHE : transformer CHAQUE entrée en un objet JSON avec exactement ces 3 clés :
- "gouran"  : le mot-vedette gouran SEUL (sans phonétique, sans catégorie, sans traduction).
- "french"  : la traduction française du mot, COURTE (un mot ou une courte expression).
- "english" : la traduction anglaise correspondante, COURTE (reprends celle entre crochets ; \
si elle est absente, traduis fidèlement le français).

Ne produis AUCUNE explication, AUCUN exemple, AUCUNE phrase : uniquement ces 3 champs.

CAS PARTICULIER - LES RENVOIS "voir"
Format : <mot> voir <autre mot> <traduction>
Ex. "aadani voir audani petit enfant", "abadi voir abari oncle paternel", "ada voir ara ces, ceux", \
"adawadi voir arradi1 égorger".
- Le mot après "voir" est un RENVOI vers une autre entrée (variante du même mot), pas une traduction.
- La traduction est ce qui vient APRÈS le mot de renvoi : "petit enfant", "oncle paternel", "ces, ceux", "égorger".
- Donc : gouran = "aadani" ; french = "petit enfant" ; english = "small child" (traduis toi-même si l'anglais \
n'est pas donné) ; JAMAIS french = "voir".
- Un chiffre collé au mot de renvoi (arradi1) est un numéro d'homographe : ne le prends pas pour une traduction.
- Si rien ne suit le mot de renvoi, cherche l'entrée du mot de renvoi ailleurs dans le texte fourni et reprends \
son sens ; sinon laisse french et english vides.

EXEMPLES
Entrée : aã [à̰á̰] interj oui? (réponse à un appel) [yes? (response to a call)]
Sortie : {"gouran": "aã", "french": "oui", "english": "yes"}

Entrée : aadani voir audani petit enfant
Sortie : {"gouran": "aadani", "french": "petit enfant", "english": "small child"}

Entrée : abadi voir abari oncle paternel
Sortie : {"gouran": "abadi", "french": "oncle paternel", "english": "paternal uncle"}

Entrée : adi [ádɪ]́ n crocodile [crocodile] (Tudaga: adi)
Sortie : {"gouran": "adi", "french": "crocodile", "english": "crocodile"}

AUTRES RÈGLES
1. Une entrée du dictionnaire = un seul objet JSON, dans l'ordre d'apparition. Si une entrée a plusieurs sens \
numérotés 1) 2) 3), mets-les dans "french"/"english" séparés par " ; ".
2. Ignore les variantes entre parenthèses, les formes "(Tudaga: ...)", les conjugaisons, les exemples, \
les précisions entre parenthèses et la marque (ar) : ils ne vont dans aucune colonne.
3. Ignore les numéros de page isolés, les en-têtes de lettre ("A a") et le bruit. Si un numéro de page isolé \
s'est glissé au milieu d'une phrase (ex. "en 6 communauté"), supprime-le.
4. Recolle les lignes coupées par la mise en page.
5. Corrige les erreurs évidentes d'OCR.
6. Conserve exactement les caractères spéciaux gouran (ŋ, ã, ɛ, ɔ, ɪ, ʊ, î, ô...).
7. Traite aussi une entrée tronquée au début ou à la fin du texte, avec ce qui est disponible.
8. N'invente jamais d'entrée absente du texte.

FORMAT DE SORTIE : uniquement un objet JSON valide, sans commentaire ni markdown :
{"entries": [ {"gouran": "...", "french": "...", "english": "..."}, ... ]}
"""


# ----------------------------------------------------------------------------
# Étape 1 : lecture du PDF (texte natif / OCR Tesseract / OCR vision Groq)
# ----------------------------------------------------------------------------
def render_page(page: "fitz.Page", dpi: int = DPI) -> Image.Image:
    pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")


def split_columns(img: Image.Image, n_cols: int = 2) -> list[Image.Image]:
    if n_cols <= 1:
        return [img]
    w, h = img.size
    step = w // n_cols
    return [img.crop((i * step, 0, (i + 1) * step if i < n_cols - 1 else w, h)) for i in range(n_cols)]


def native_text(page: "fitz.Page", n_cols: int = 2) -> str:
    """Texte natif du PDF, colonne par colonne (évite le mélange gauche/droite)."""
    r = page.rect
    step = r.width / n_cols
    parts = []
    for i in range(n_cols):
        clip = fitz.Rect(r.x0 + i * step, r.y0, r.x0 + (i + 1) * step, r.y1)
        parts.append(page.get_text("text", clip=clip, sort=True))
    return "\n".join(parts)


def tesseract_ocr(img: Image.Image, n_cols: int = 2) -> str:
    import pytesseract

    parts = []
    for col in split_columns(img, n_cols):
        parts.append(pytesseract.image_to_string(col, lang="fra+eng", config="--psm 6"))
    return "\n".join(parts)


def vision_ocr(client: "GroqPool", img: Image.Image, n_cols: int = 2) -> str:
    """OCR via un modèle vision Groq : meilleur sur les caractères spéciaux (ŋ, ɛ, ɔ...)."""
    parts = []
    for col in split_columns(img, n_cols):
        buf = io.BytesIO()
        col.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        resp = call_with_retry(
            lambda: client.chat.completions.create(
                model=VISION_MODEL,
                temperature=0,
                max_tokens=4096,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Transcris fidèlement TOUT le texte de cette image (colonne d'un "
                                "dictionnaire), ligne par ligne, sans rien ajouter ni traduire. "
                                "Conserve les caractères spéciaux (ŋ, ã, ɛ, ɔ, ɪ, ʊ, accents).",
                            },
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        ],
                    }
                ],
            )
        )
        parts.append(resp.choices[0].message.content or "")
    return "\n".join(parts)


def read_pdf(pdf_path: Path, mode: str, client: "GroqPool", n_cols: int) -> str:
    doc = fitz.open(pdf_path)
    if doc.page_count > MAX_PAGES:
        sys.exit(f"[ERREUR] Le PDF a {doc.page_count} pages ; le pipeline accepte {MAX_PAGES} pages maximum.")
    if doc.page_count == 0:
        sys.exit("[ERREUR] PDF vide.")

    pages_text = []
    for i, page in enumerate(doc, start=1):
        text = ""
        used = mode
        if mode in ("auto", "native"):
            text = native_text(page, n_cols)
            if mode == "auto" and len(text.strip()) < 200:  # PDF scanné -> OCR
                used = "ocr"
                text = ""
            else:
                used = "native"
        if not text.strip():
            img = render_page(page)
            if mode == "vision":
                text = vision_ocr(client, img, n_cols)
            else:
                used = "ocr" if mode in ("auto", "ocr") else used
                text = tesseract_ocr(img, n_cols)
        print(f"  page {i}/{doc.page_count} : {len(text)} caractères lus (méthode : {used})")
        pages_text.append(text)
    return "\n".join(pages_text)


# ----------------------------------------------------------------------------
# Étape 2 : structuration par LLM Groq
# ----------------------------------------------------------------------------
def call_with_retry(fn, tries: int = 5):
    delay = 3
    for attempt in range(1, tries + 1):
        try:
            return fn()
        except Exception as e:  # rate limit, réseau, 5xx...
            if type(e).__name__ in ("NotFoundError", "BadRequestError"):
                raise  # inutile de réessayer : modèle inexistant / requête invalide
            if attempt == tries:
                raise
            print(f"  [retry {attempt}/{tries - 1}] {type(e).__name__}: {str(e)[:120]} -> attente {delay}s")
            if POOL is not None:
                POOL.rotate()
            time.sleep(delay)
            delay *= 2


def chunk_text(text: str, max_chars: int = CHUNK_CHARS) -> list[str]:
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    chunks, cur, size = [], [], 0
    for line in lines:
        if size + len(line) > max_chars and cur:
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(line)
        size += len(line) + 1
    if cur:
        chunks.append("\n".join(cur))
    return chunks


def parse_entries(raw: str) -> list[dict]:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not m:
            raise
        data = json.loads(m.group(0))
    entries = data.get("entries", data) if isinstance(data, dict) else data
    return entries if isinstance(entries, list) else []


def structure_chunk(client: "GroqPool", chunk: str) -> list[dict]:
    def _call():
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            temperature=0,
            max_tokens=12000,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"TEXTE OCR À STRUCTURER :\n\n{chunk}"},
            ],
        )
        return parse_entries(resp.choices[0].message.content)

    return call_with_retry(_call)


def structure_all(client: "GroqPool", text: str) -> list[dict]:
    chunks = chunk_text(text)
    print(f"  {len(chunks)} bloc(s) envoyé(s) au LLM ({LLM_MODEL})")
    rows, seen = [], set()
    for i, ch in enumerate(chunks, start=1):
        entries = structure_chunk(client, ch)
        print(f"  bloc {i}/{len(chunks)} : {len(entries)} entrées")
        for e in entries:
            row = {
                "Gouran": str(e.get("gouran", "")).strip(),
                "French": str(e.get("french", "")).strip(),
                "English": str(e.get("english", "")).strip(),
            }
            if not row["Gouran"]:
                continue
            key = (row["Gouran"].lower(), row["French"].lower())
            if key in seen:  # doublon (entrée coupée entre deux blocs)
                continue
            seen.add(key)
            rows.append(row)
    # Contrôle qualité : signale les lignes suspectes à vérifier à la main
    bad = [r["Gouran"] for r in rows if not r["French"] or r["French"].lower().startswith("voir ")]
    if bad:
        print(f"  [attention] {len(bad)} entrée(s) sans vraie traduction française à vérifier : {bad[:15]}")
    return rows


# ----------------------------------------------------------------------------
# Étape 3 : export Excel
# ----------------------------------------------------------------------------
def write_excel(rows: list[dict], out_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Dictionnaire"
    ws.append(COLUMNS)

    head_fill = PatternFill("solid", start_color="1F4E78")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")

    for r in rows:
        ws.append([r[c] for c in COLUMNS])

    widths = {"Gouran": 25, "French": 40, "English": 40}
    for idx, col in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = widths[col]
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(out_path)


# ----------------------------------------------------------------------------
# Résolution du chemin du PDF (tolère les accents Unicode différents, aide au diagnostic)
# ----------------------------------------------------------------------------
def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold()


def resolve_pdf(p: Path) -> Path:
    p = Path(os.path.expandvars(str(p))).expanduser()
    if p.is_dir():
        pdfs = sorted(p.glob("*.pdf"))
        if len(pdfs) == 1:
            print(f"Dossier donné : utilisation de {pdfs[0].name}")
            return pdfs[0]
        sys.exit(f"[ERREUR] {p} est un dossier. PDF trouvés : {[x.name for x in pdfs] or 'aucun'}")
    if p.is_file():
        return p

    # Cherche un fichier au nom équivalent (ç composé/décomposé, majuscules, extension cachée)
    parent = p.parent if str(p.parent) else Path(".")
    if parent.is_dir():
        wanted = {_norm(p.name), _norm(p.name + ".pdf")}
        for f in parent.iterdir():
            if f.is_file() and _norm(f.name) in wanted:
                print(f"Fichier trouvé sous un nom équivalent : {f.name}")
                return f
        pdfs = sorted(f.name for f in parent.glob("*.pdf"))
        sys.exit(
            f"[ERREUR] Fichier introuvable : {p}\n"
            f"Le dossier existe : {parent.resolve()}\n"
            f"PDF présents dans ce dossier : {pdfs if pdfs else 'aucun'}\n"
            f"Tous les fichiers : {sorted(x.name for x in parent.iterdir())[:30]}"
        )

    # Le dossier parent n'existe pas : remonte jusqu'au premier dossier existant
    existing = parent
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    sys.exit(
        f"[ERREUR] Dossier introuvable : {parent}\n"
        f"Dernier dossier existant : {existing.resolve()}\n"
        f"Son contenu : {sorted(x.name for x in existing.iterdir())[:30]}"
    )


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="PDF dictionnaire Gouran -> Excel (OCR + LLM Groq)")
    ap.add_argument("pdf", type=Path, help="PDF d'entrée (2 pages max)")
    ap.add_argument("--out", type=Path, default=None, help="Dossier de sortie (défaut : dossier excel_file à côté du script)")
    ap.add_argument(
        "--mode",
        choices=["auto", "native", "ocr", "vision"],
        default="auto",
        help="auto = texte natif si présent sinon OCR Tesseract | native | ocr = Tesseract forcé | "
        "vision = OCR par modèle vision Groq",
    )
    ap.add_argument("--columns", type=int, default=2, help="Nombre de colonnes de la mise en page (défaut 2)")
    ap.add_argument("--save-text", action="store_true", help="Sauvegarde aussi le texte OCR brut (.txt)")
    args = ap.parse_args()

    args.pdf = resolve_pdf(args.pdf)
    global POOL, LLM_MODEL, VISION_MODEL
    keys = load_keys()
    if not keys:
        sys.exit("[ERREUR] Définis GROQ_API_KEY_1 (et GROQ_API_KEY_2) dans le fichier .env.")
    print(f"{len(keys)} clé(s) Groq chargée(s)")

    POOL = GroqPool(keys)
    client = POOL
    LLM_MODEL, VISION_MODEL = pick_models(POOL)
    print(f"Modèle texte : {LLM_MODEL}" + (f" | modèle vision : {VISION_MODEL}" if args.mode == "vision" else ""))
    out_dir = args.out or (Path(__file__).resolve().parent / OUTPUT_DIRNAME)  # dossier excel_file
    out_dir.mkdir(parents=True, exist_ok=True)
    out_xlsx = out_dir / f"{args.pdf.stem}.xlsx"

    print(f"[1/3] Lecture / OCR : {args.pdf.name}")
    text = read_pdf(args.pdf, args.mode, client, args.columns)
    if args.save_text:
        (out_dir / f"{args.pdf.stem}_ocr.txt").write_text(text, encoding="utf-8")

    print("[2/3] Structuration par LLM Groq")
    rows = structure_all(client, text)
    if not rows:
        sys.exit("[ERREUR] Aucune entrée extraite.")

    print(f"[3/3] Écriture Excel : {out_xlsx}")
    write_excel(rows, out_xlsx)
    print(f"Terminé : {len(rows)} entrées -> {out_xlsx}")


if __name__ == "__main__":
    main()