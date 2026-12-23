import io
import json
import os
import re
from itertools import zip_longest
from typing import List, Optional

import numpy as np
import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image

from app_config import settings
from vision_model import build_vision_model
from llm import build_llm

COLUMNS = ["massa", "francais", "pagesource", "validation"]


# ----------------------------- Export Excel -----------------------------
XLSX_WIDTHS = {"massa": 55, "francais": 65, "pagesource": 12, "validation": 14}


def save_xlsx(rows: List[dict], path: str) -> None:
    rows_to_workbook(rows).save(path)


def rows_to_xlsx_bytes(rows: List[dict]) -> bytes:
    buf = io.BytesIO()
    rows_to_workbook(rows).save(buf)
    return buf.getvalue()


def rows_to_workbook(rows: List[dict]) -> Workbook:
    wb = Workbook()
    ws = wb.active
    ws.title = "corpus"
    head_font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
    head_fill = PatternFill("solid", start_color="1F4E78")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c, name in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=c, value=name)
        cell.font, cell.fill, cell.border = head_font, head_fill, border
        cell.alignment = Alignment(horizontal="center", vertical="center")
    body_font = Font(name="Arial", size=11)
    for r, row in enumerate(rows, 2):
        for c, name in enumerate(COLUMNS, 1):
            v = row.get(name, "")
            if name == "pagesource" and str(v).isdigit():
                v = int(v)                      # numérique : triable/filtrable dans Excel
            cell = ws.cell(row=r, column=c, value=v)
            if isinstance(v, str) and v.startswith("="):
                cell.data_type = "s"            # jamais interprété comme une formule
            cell.font, cell.border = body_font, border
            cell.alignment = Alignment(wrap_text=True, vertical="top",
                                       horizontal="center" if name in ("pagesource", "validation") else "left")
    for c, name in enumerate(COLUMNS, 1):
        ws.column_dimensions[get_column_letter(c)].width = XLSX_WIDTHS[name]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{max(len(rows) + 1, 1)}"
    return wb


# ----------------------------- Pipeline -----------------------------
def _read(name):
    with open(os.path.join(settings.prompt_dir, name), encoding="utf-8") as f:
        return f.read()


def parse_pages(spec: Optional[str], n: int) -> List[int]:
    """'1-3,5' -> [0,1,2,4] (indices 0-based). None -> toutes les pages."""
    if not spec:
        return list(range(n))
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a) - 1, int(b)))
        elif part:
            out.append(int(part) - 1)
    return [i for i in out if 0 <= i < n]


def pdf_pages(data: bytes, pages: Optional[str]):
    doc = pymupdf.open(stream=data, filetype="pdf")
    for i in parse_pages(pages, len(doc)):
        pix = doc[i].get_pixmap(dpi=settings.pdf_dpi)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        yield i + 1, img


def _extract_json(text: str):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    s, e = text.find("["), text.rfind("]")
    if s != -1 and e > s:
        try:
            return json.loads(text[s:e + 1])
        except json.JSONDecodeError:
            pass
    s, e = text.find("{"), text.rfind("}")
    if s != -1 and e > s:
        try:
            obj = json.loads(text[s:e + 1])
            if isinstance(obj, dict) and "rows" in obj:
                return obj["rows"]
        except json.JSONDecodeError:
            pass
    objs = []  # sortie tronquée : on récupère les objets complets
    for m in re.finditer(r"\{[^{}]*\}", text):
        try:
            objs.append(json.loads(m.group(0)))
        except json.JSONDecodeError:
            continue
    if objs:
        return objs
    raise ValueError("JSON introuvable dans la sortie du LLM")


def _clean_rows(data, page_number) -> List[dict]:
    rows = []
    for r in data:
        if not isinstance(r, dict):
            continue
        massa = str(r.get("massa") or "").strip()
        fr = str(r.get("francais") or "").strip()
        if not massa and not fr:
            continue
        rows.append({
            "massa": massa,
            "francais": fr,
            "pagesource": str(page_number) if page_number else "",  # rempli par le code
            "validation": "",                                       # toujours vide
        })
    return rows


# ----------------------------- Découpage en colonnes -----------------------------
def _longest_run(col):
    d = np.diff(np.concatenate(([0], col.astype(np.int8), [0])))
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    if len(s) == 0:
        return 0, 0, 0
    k = int(np.argmax(e - s))
    return int(e[k] - s[k]), int(s[k]), int(e[k])


def _band(ink, x, n, H):
    """Plage de colonnes contiguës formant un trait vertical épais autour de x."""
    ok = lambda c: _longest_run(ink[:, c])[0] >= 0.5 * n
    lo = hi = x
    while lo - 1 >= 0 and ok(lo - 1):
        lo -= 1
    while hi + 1 < ink.shape[1] and ok(hi + 1):
        hi += 1
    return lo, hi


def split_columns(img: Image.Image):
    """Coupe la page sur la ligne verticale centrale du tableau.
    Retourne (colonne_gauche, colonne_droite) ou None si le tableau n'est pas détecté."""
    ink = np.array(img.convert("L")) < 170
    H, W = ink.shape
    best = None
    for x in range(int(0.3 * W), int(0.7 * W)):
        n, s, e = _longest_run(ink[:, x])
        if best is None or n > best[0]:
            best = (n, x, s, e)
    n, x0, y0, y1 = best
    if n < 0.2 * H:
        return None
    d_lo, d_hi = _band(ink, x0, n, H)

    def border(lo, hi):
        c = [(_longest_run(ink[:, x])[0], x) for x in range(lo, hi)]
        m = max(c)
        return _band(ink, m[1], n, H) if m[0] >= 0.8 * n else None

    lb = border(0, int(0.2 * W))
    rb = border(int(0.8 * W), W)
    pad = max(3, (d_hi - d_lo) + 2)
    left_x0 = 0 if lb is None else lb[1] + pad
    right_x1 = W if rb is None else rb[0] - pad
    # traits horizontaux (haut/bas du tableau) : on les exclut aussi
    top, bot = y0 + pad, y1 - pad
    return (img.crop((left_x0, top, d_lo - pad, bot)),
            img.crop((d_hi + pad + 1, top, right_x1, bot)))


def lines_of(text):
    return [l.strip() for l in text.splitlines() if l.strip()]


# ----------------------------- Alignement par position des lignes -----------------------------
TERMINAL = ".!?»…”)"


def _ends(t):
    t = t.rstrip()
    return bool(t) and t[-1] in TERMINAL


def text_lines(col_img, min_h=3):
    """Détecte les lignes de texte d'une colonne : liste de (y_haut, y_bas),
    en séparant les lignes qui se touchent."""
    ink = np.array(col_img.convert("L")) < 170
    h_, w_ = ink.shape
    for x in range(w_):                      # colonnes quasi pleines = trait vertical résiduel
        if _longest_run(ink[:, x])[0] > 0.5 * h_:
            ink[:, x] = False
    for y_ in range(h_):                     # lignes quasi pleines = trait horizontal résiduel
        if ink[y_].sum() > 0.9 * w_:
            ink[y_] = False
    prof = ink.sum(axis=1).astype(float)
    n = len(prof)
    on = prof > 0
    runs, y = [], 0
    while y < n:
        if on[y]:
            s = y
            while y < n and on[y]:
                y += 1
            runs.append([s, y])
        else:
            y += 1
    if not runs:
        return []
    hs = sorted(b - a for a, b in runs)
    base = hs[int(0.75 * (len(hs) - 1))]
    merged, k = [], 0
    while k < len(runs):                     # points des i, accents ou queues détachés : rattachés à leur ligne
        a, b = runs[k]
        if (b - a) < 0.4 * base:
            g_next = runs[k + 1][0] - b if k + 1 < len(runs) else 10 ** 9
            g_prev = a - merged[-1][1] if merged else 10 ** 9
            if min(g_next, g_prev) < 0.5 * base:
                if g_next <= g_prev:
                    runs[k + 1][0] = a
                else:
                    merged[-1][1] = b
                k += 1
                continue
        merged.append([a, b])
        k += 1
    runs = merged
    hs = sorted(b - a for a, b in runs)
    base = hs[int(0.75 * (len(hs) - 1))]
    out = []
    for a, b in runs:
        h = b - a
        k = max(1, int(round(h / base))) if h > 1.5 * base else 1
        if k == 1:
            out.append((a, b))
            continue
        seg = prof[a:b]
        cuts = [a]
        for i in range(1, k):
            t = int(i * h / k)
            lo, hi = max(1, t - int(base * 0.4)), min(h - 1, t + int(base * 0.4))
            cuts.append(a + lo + int(np.argmin(seg[lo:hi + 1])))
        cuts.append(b)
        out += [(cuts[i], cuts[i + 1]) for i in range(k)]
    return [(a, b) for a, b in out if b - a >= min_h]


def pair_events(L, R):
    """Associe les lignes massa (L) et françaises (R) situées à la même hauteur."""
    cl = [(a + b) / 2 for a, b in L]
    cr = [(a + b) / 2 for a, b in R]
    diffs = [y - x for c in (cl, cr) for x, y in zip(c, c[1:])]
    tol = 0.5 * (float(np.median(diffs)) if diffs else 14.0)
    i = j = 0
    ev = []
    while i < len(cl) or j < len(cr):
        if i < len(cl) and j < len(cr) and abs(cl[i] - cr[j]) <= tol:
            ev.append((i, j))
            i += 1
            j += 1
        elif j >= len(cr) or (i < len(cl) and cl[i] < cr[j]):
            ev.append((i, None))
            i += 1
        else:
            ev.append((None, j))
            j += 1
    return ev


def align_by_position(L, R, g, d, page_number):
    """Alignement géométrique, comme dans le PDF :
    - les lignes situées à la même hauteur forment une paire ;
    - une ligne sans vis-à-vis prolonge le groupe précédent ;
    - un groupe se ferme quand la ligne française finit par une ponctuation finale."""
    groups, cur = [], None
    for i, j in pair_events(L, R):
        if i is not None and j is not None:
            if cur is None:
                cur = {"g": [], "d": []}
                groups.append(cur)
            cur["g"].append(i)
            cur["d"].append(j)
            if _ends(d[j]):
                cur = None
        else:  # ligne sans vis-à-vis : prolonge le groupe précédent
            if not groups:
                cur = {"g": [], "d": []}
                groups.append(cur)
            tgt = groups[-1]
            if i is not None:
                tgt["g"].append(i)
            else:
                tgt["d"].append(j)
                if tgt is cur and _ends(d[j]):
                    cur = None
    return [{
        "massa": " ".join(g[i] for i in grp["g"]),
        "francais": " ".join(d[j] for j in grp["d"]),
        "pagesource": str(page_number) if page_number else "",
        "validation": "",
    } for grp in groups]


# ----------------------------- Alignement de repli par LLM -----------------------------
ALIGN_SYSTEM = (
    "Tu aides à aligner un corpus bilingue massa/français. Tu reçois deux listes de lignes numérotées "
    "d'une même page : G (massa, colonne gauche) et D (français, colonne droite). Elles se suivent dans le "
    "même ordre mais pas ligne à ligne : une phrase française peut occuper plusieurs lignes, une réplique "
    "massa aussi. Regroupe-les en unités qui se correspondent. "
    'Réponds UNIQUEMENT par un tableau JSON, par exemple : [{"g":[1],"d":[1,2]},{"g":[2,3],"d":[3]}]. '
    "Règles : chaque numéro de G et de D apparaît exactement une fois ; les numéros restent dans l'ordre "
    "croissant ; les lignes d'un groupe sont consécutives ; ne recopie jamais le texte ; fais des groupes "
    "aussi petits que possible tout en respectant le sens (1 ligne G pour 1 ligne D = un groupe)."
)


def align_prompt(g, d):
    gs = "\n".join(f"{i}. {t}" for i, t in enumerate(g, 1))
    ds = "\n".join(f"{i}. {t}" for i, t in enumerate(d, 1))
    return f"G (massa) :\n{gs}\n\nD (français) :\n{ds}"


def check_groups(groups, ng, nd):
    """Chaque ligne doit être utilisée une fois, dans l'ordre, par groupes consécutifs."""
    if not isinstance(groups, list) or not groups:
        raise ValueError("liste de groupes vide")
    seen_g, seen_d = [], []
    for grp in groups:
        g, d = grp.get("g", []), grp.get("d", [])
        if not g and not d:
            raise ValueError("groupe vide")
        for lst in (g, d):
            if any(not isinstance(i, int) for i in lst) or lst != list(range(lst[0], lst[0] + len(lst))) if lst else False:
                raise ValueError(f"groupe non consécutif: {grp}")
        seen_g += g
        seen_d += d
    if seen_g != list(range(1, ng + 1)):
        raise ValueError(f"lignes massa mal couvertes (attendu 1..{ng}, reçu {seen_g})")
    if seen_d != list(range(1, nd + 1)):
        raise ValueError(f"lignes français mal couvertes (attendu 1..{nd}, reçu {seen_d})")


def build_rows(groups, g, d, page_number):
    return [{
        "massa": " ".join(g[i - 1] for i in grp.get("g", [])),
        "francais": " ".join(d[i - 1] for i in grp.get("d", [])),
        "pagesource": str(page_number) if page_number else "",
        "validation": "",
    } for grp in groups]


def fallback_rows(g, d, page_number):
    return [{"massa": a or "", "francais": b or "",
             "pagesource": str(page_number) if page_number else "",
             "validation": "A VERIFIER"} for a, b in zip_longest(g, d)]


class Pipeline:
    def __init__(self):
        self.vision = build_vision_model()
        self.llm = build_llm()
        self.system_prompt = _read("system_prompt.txt")
        self.user_tpl = _read("user_template.txt")

    def health(self) -> dict:
        return {"vision": self.vision.health(), "llm": self.llm.health()}

    def ocr(self, image: Image.Image, task: Optional[str] = None) -> str:
        return self.vision.extract(image, task)

    def structure(self, raw_text: str, page_number: Optional[int]) -> List[dict]:
        user = (self.user_tpl
                .replace("{page_number}", str(page_number) if page_number else "(non fournie)")
                .replace("{raw_text}", raw_text))
        last_err = None
        for attempt in range(2):
            u = user if attempt == 0 else user + "\n\nRappel : réponds UNIQUEMENT par un tableau JSON valide."
            out = self.llm.generate(self.system_prompt, u)
            try:
                return _clean_rows(_extract_json(out), page_number)
            except Exception as e:  # noqa: BLE001
                last_err = e
        raise ValueError(f"Structuration échouée: {last_err}")

    def align(self, g, d, page_number):
        """Repli : alignement par le LLM (il renvoie des numéros de lignes, jamais du texte)."""
        if not g and not d:
            return []
        prompt = align_prompt(g, d)
        last = None
        for attempt in range(2):
            u = prompt if attempt == 0 else prompt + f"\n\nTa réponse précédente était invalide ({last}). Corrige-la."
            out = self.llm.generate(ALIGN_SYSTEM, u)
            try:
                groups = _extract_json(out)
                check_groups(groups, len(g), len(d))
                return build_rows(groups, g, d, page_number)
            except Exception as e:  # noqa: BLE001
                last = e
        return fallback_rows(g, d, page_number)

    def process_image(self, image: Image.Image, page_number: Optional[int], task: Optional[str] = None):
        use_cols = settings.provider == "groq" and os.getenv("SPLIT_COLUMNS", "1") == "1"
        cols = split_columns(image) if use_cols else None
        if cols is None:  # ancien chemin (Kaggle, ou tableau non détecté)
            raw = self.ocr(image, task)
            return self.structure(raw, page_number), raw
        L, R = text_lines(cols[0]), text_lines(cols[1])
        g = lines_of(self.vision.extract(cols[0], f"colonne:{len(L)}"))
        if len(g) != len(L):  # une nouvelle tentative si Vision a fusionné ou omis des lignes
            g = lines_of(self.vision.extract(cols[0], f"colonne:{len(L)}"))
        d = lines_of(self.vision.extract(cols[1], f"colonne:{len(R)}"))
        if len(d) != len(R):
            d = lines_of(self.vision.extract(cols[1], f"colonne:{len(R)}"))
        g = [re.sub(r"^~\s*", "“ ", t) for t in g]   # guillemet ouvrant lu comme ~
        if len(L) == len(g) and len(R) == len(d):
            rows = align_by_position(L, R, g, d, page_number)
            mode = "position"
        else:  # repli : alignement par le LLM, à relire
            rows = self.align(g, d, page_number)
            for r in rows:
                r["validation"] = r["validation"] or "A VERIFIER"
            mode = f"LLM (lignes détectées massa={len(L)}/lues {len(g)}, français={len(R)}/lues {len(d)})"
        raw = f"[alignement : {mode}]\n=== MASSA ===\n" + "\n".join(g) + "\n\n=== FRANCAIS ===\n" + "\n".join(d)
        return rows, raw

    def process_file(self, data: bytes, filename: str, pages=None, page_offset=0,
                     page_number=None, task=None, include_raw=False):
        rows, errors, raw_all = [], [], {}
        if filename.lower().endswith(".pdf"):
            items = ((n + page_offset, img) for n, img in pdf_pages(data, pages))
        else:
            items = [(page_number, Image.open(io.BytesIO(data)).convert("RGB"))]
        n_pages = 0
        for num, img in items:
            n_pages += 1
            try:
                r, raw = self.process_image(img, num, task)
                rows += r
                if include_raw:
                    raw_all[str(num or "image")] = raw
            except Exception as e:  # noqa: BLE001
                errors.append(f"page {num}: {e}")
        return rows, errors, raw_all, n_pages