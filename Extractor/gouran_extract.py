#!/usr/bin/env python3
"""
Pipeline d'extraction : dictionnaire Gouran-Français-Anglais (PDF de 2 pages max)
    PDF  ->  OCR  ->  LLM Groq (structuration JSON)  ->  Excel (même nom que le PDF)

Sortie : UNIQUEMENT le fichier Excel (colonnes : Gouran | French | English)
         (le .txt d'OCR n'est créé que si tu passes --save-text)

Installation :
    pip install pymupdf pillow pytesseract groq openpyxl python-dotenv numpy
    + Tesseract OCR (seulement pour les modes auto/ocr, avec les langues fra et eng)

Clés API : fichier .env (GROQ_API_KEY_1 et GROQ_API_KEY_2)

Utilisation :
    python gouran_extract.py exemplaire/dict_Gouran-French_003.pdf --mode vision
    python gouran_extract.py exemplaire/dict_Gouran-French_003.pdf --mode ocr
    python gouran_extract.py dict_Gouran-French_003.pdf --out ./autre_dossier   # (défaut : ./excel_file)
"""

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import unicodedata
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
OUTPUT_DIRNAME = "excel_file"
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
LLM_MODEL = TEXT_MODEL_PREFS[0]       # remplacé au lancement par pick_models()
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
        if kind == "texte":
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
    """Lit GROQ_API_KEY, GROQ_API_KEY_1, GROQ_API_KEY_2, ..."""
    keys = []
    for name in ("GROQ_API_KEY", "GROQ_API_KEY_1", "GROQ_API_KEY_2", "GROQ_API_KEY_3"):
        v = os.getenv(name, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys


POOL = None  # défini dans main()

SYSTEM_PROMPT = """Tu es un expert en lexicographie des langues africaines (gouran / daza-tedaga) \
et en structuration de dictionnaires bilingues.

On te donne le texte (issu d'un OCR) de 2 pages d'un dictionnaire Gouran-Français-Anglais sur deux colonnes. \
Chaque entrée commence par un mot-vedette GOURAN, puis éventuellement une phonétique entre crochets, une \
catégorie grammaticale (n, adj, adv, v3, interj, n.pr, (ar)...), la traduction FRANÇAISE, la traduction \
anglaise entre crochets [ ], parfois un exemple, des formes "(Tudaga: ...)".

══════ RÈGLE D'OR : DISTINGUER LE GOURAN DU FRANÇAIS ══════
- Le mot-vedette est en GOURAN. Les mots qui suivent et qui sont du FRANÇAIS en sont la traduction.
- La traduction française = la suite de mots FRANÇAIS qui suit immédiatement le mot gouran (ou sa phonétique / \
sa catégorie). Elle s'arrête dès qu'apparaît un mot qui n'est PAS français (un autre mot gouran), un crochet [ ], \
une parenthèse ( ) ou le début de l'entrée suivante.
- Pour savoir si un mot est français ou gouran, juge sa forme : "petit", "enfant", "oncle", "paternel", "ces", \
"ceux", "égorger", "crocodile" sont français ; "audani", "abari", "ara", "arradi" sont gouran.

══════ LE MOT "voir" (RENVOI) ══════
"voir" est un mot français, mais ici c'est un MARQUEUR DE RENVOI, jamais une traduction.
Structure : <mot gouran> voir <mot gouran de renvoi> <traduction française>
- "voir" ET le mot gouran qui le suit sont à IGNORER : ils ne vont dans aucune colonne.
- La traduction est la suite de mots français placée APRÈS le mot de renvoi.

Exemples :
  "aadani voir audani petit enfant"  -> gouran="aadani", french="petit enfant"
  "abadi voir abari oncle paternel"  -> gouran="abadi",  french="oncle paternel"
  "ada voir ara ces, ceux"           -> gouran="ada",    french="ces, ceux"
  "adawadi voir arradi1 égorger"     -> gouran="adawadi", french="égorger"
- INTERDIT : french qui commence par "voir", qui contient le mot de renvoi (audani, abari...), ou qui vaut "voir".
- Un chiffre collé au mot de renvoi (arradi1) est un numéro d'homographe : ignore-le.
- Si aucune traduction ne suit le mot de renvoi, laisse french et english VIDES (n'invente pas).

══════ SORTIE ══════
Pour CHAQUE entrée, un objet JSON avec exactement 3 clés :
- "gouran"  : le mot-vedette gouran seul (sans phonétique, catégorie ni traduction).
- "french"  : la traduction française, COURTE, telle qu'écrite dans le texte.
- "english" : l'anglais entre crochets [ ] s'il existe ; sinon traduis fidèlement le français. \
Jamais "see ..." comme traduction.

Exemples complets :
  aã [à̰á̰] interj oui? (réponse à un appel) [yes? (response to a call)]
  -> {"gouran": "aã", "french": "oui", "english": "yes"}
  adi [ádɪ]́ n crocodile [crocodile] (Tudaga: adi)
  -> {"gouran": "adi", "french": "crocodile", "english": "crocodile"}
  aadani voir audani petit enfant
  -> {"gouran": "aadani", "french": "petit enfant", "english": "small child"}

AUTRES RÈGLES
1. Une entrée = un objet JSON, dans l'ordre d'apparition. Plusieurs sens numérotés 1) 2) -> séparés par " ; ".
2. Ignore : variantes entre parenthèses, "(Tudaga: ...)", conjugaisons, exemples, précisions, marque (ar).
3. Ignore numéros de page isolés, en-têtes de lettre ("A a") et bruit.
4. Recolle les lignes coupées par la mise en page ; corrige les erreurs évidentes d'OCR.
5. Conserve exactement les caractères spéciaux gouran (ŋ, ã, ɛ, ɔ, ɪ, ʊ, î, ô...).
6. N'invente jamais une entrée absente du texte.

FORMAT : uniquement un objet JSON valide, sans commentaire ni markdown :
{"entries": [ {"gouran": "...", "french": "...", "english": "..."}, ... ]}
"""

VISION_PROMPT = (
    "Transcris fidèlement TOUT le texte de cette colonne de dictionnaire, entrée par entrée, "
    "une entrée par ligne, dans l'ordre. Ne traduis rien, n'ajoute rien, ne supprime rien "
    "(garde les mots 'voir' et les mots de renvoi tels quels). "
    "Conserve les caractères spéciaux (ŋ, ã, ɛ, ɔ, ɪ, ʊ, accents). "
    "Réponds UNIQUEMENT avec la transcription, sans phrase d'introduction ni commentaire."
)


# ----------------------------------------------------------------------------
# Étape 1 : lecture du PDF (texte natif / OCR Tesseract / OCR vision Groq)
# ----------------------------------------------------------------------------
def render_page(page: "fitz.Page", dpi: int = DPI) -> Image.Image:
    pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")


def split_columns(img: Image.Image, n_cols: int = 2) -> list[Image.Image]:
    """Coupe dans la plus large bande blanche près du milieu (colonnes séparées par des espaces)."""
    if n_cols <= 1:
        return [img]
    import numpy as np

    w, h = img.size
    dark = (np.asarray(img.convert("L")) < 160).sum(axis=0)  # pixels sombres par colonne de pixels
    lo, hi = int(w * 0.35), int(w * 0.65)
    best_start, best_len, cur_start = None, 0, None
    for x in range(lo, hi):
        if dark[x] <= 2:  # bande quasi vide
            cur_start = x if cur_start is None else cur_start
            if x - cur_start + 1 > best_len:
                best_start, best_len = cur_start, x - cur_start + 1
        else:
            cur_start = None
    cut = best_start + best_len // 2 if best_start is not None else w // 2
    print(f"  [colonnes] coupure à x={cut}/{w}" + ("" if best_start is not None else " (milieu par défaut)"))
    return [img.crop((0, 0, cut, h)), img.crop((cut, 0, w, h))]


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
                            {"type": "text", "text": VISION_PROMPT},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                        ],
                    }
                ],
            )
        )
        parts.append(resp.choices[0].message.content or "")
    return "\n".join(parts)


NOISE_RE = re.compile(r"^(voici|here is|here's|transcription|the following|ci-dessous)\b", re.IGNORECASE)


def clean_ocr_text(text: str) -> str:
    """Retire les phrases d'introduction ajoutées par le modèle vision."""
    return "\n".join(l for l in text.splitlines() if not NOISE_RE.match(l.strip()))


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
        text = clean_ocr_text(text)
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
                raise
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


def clean_translation(text: str) -> str:
    """Retire les résidus de renvoi : 'voir audani petit enfant' -> 'petit enfant'."""
    t = (text or "").strip()
    t = re.sub(r"^(?:voir|cf\.?|see)\s+\S+\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", t)  # crochets / parenthèses résiduels
    t = re.sub(r"\s{2,}", " ", t).strip(" ;,.")
    return t


# Renvois "X voir Y traduction" : Y (1 mot gouran) est ignoré, la traduction est ce qui suit.
VOIR_RE = re.compile(r"^(?P<g>[^\[\(]+?)\s+voir\s+(?P<ref>\S+)\s*(?P<fr>.*)$", re.IGNORECASE)


def build_voir_map(text: str) -> dict[str, str]:
    """gouran -> traduction française, pour toutes les lignes 'X voir Y traduction'."""
    m = {}
    for line in text.splitlines():
        r = VOIR_RE.match(line.strip())
        if r and len(r.group("g").split()) <= 2:  # mot-vedette = 1 ou 2 mots
            fr = re.sub(r"\(.*?\)|\[.*?\]", "", r.group("fr")).strip(" ;,.")
            m[r.group("g").strip().lower()] = fr
    return m


def fix_voir_rows(rows: list[dict], text: str) -> None:
    """Force en Python la bonne traduction française des entrées de renvoi."""
    voir_map = build_voir_map(text)
    fixed = 0
    for r in rows:
        key = r["Gouran"].strip().lower()
        if key in voir_map:
            new_fr = voir_map[key]
            if r["French"] != new_fr:
                fixed += 1
            r["French"] = new_fr
            if not new_fr:
                r["English"] = ""
    print(f"  [voir] {len(voir_map)} renvoi(s) détecté(s), {fixed} corrigé(s)")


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
                "French": clean_translation(str(e.get("french", ""))),
                "English": clean_translation(str(e.get("english", ""))),
            }
            if not row["Gouran"]:
                continue
            key = (row["Gouran"].lower(), row["French"].lower())
            if key in seen:  # doublon (entrée coupée entre deux blocs)
                continue
            seen.add(key)
            rows.append(row)

    fix_voir_rows(rows, text)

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
# Résolution du chemin du PDF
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
    ap.add_argument("--out", type=Path, default=None, help="Dossier de sortie (défaut : excel_file à côté du script)")
    ap.add_argument(
        "--mode",
        choices=["auto", "native", "ocr", "vision"],
        default="auto",
        help="auto = texte natif si présent sinon OCR Tesseract | native | ocr = Tesseract forcé | "
        "vision = OCR par modèle vision Groq",
    )
    ap.add_argument("--columns", type=int, default=2, help="Nombre de colonnes de la mise en page (défaut 2)")
    ap.add_argument("--save-text", action="store_true", help="Sauvegarde aussi le texte OCR brut (.txt) - débogage")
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
    out_dir = args.out or (Path(__file__).resolve().parent / OUTPUT_DIRNAME)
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