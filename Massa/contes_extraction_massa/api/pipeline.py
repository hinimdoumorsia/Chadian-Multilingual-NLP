import io
import json
import os
import re
from typing import List, Optional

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

    def process_image(self, image: Image.Image, page_number: Optional[int], task: Optional[str] = None):
        raw = self.ocr(image, task)
        rows = self.structure(raw, page_number)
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