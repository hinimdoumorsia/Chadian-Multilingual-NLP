import csv
import io
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image

from app_config import settings
from .pipeline import COLUMNS, Pipeline, rows_to_xlsx_bytes
from .schemas import ExtractResponse, StructureRequest

pipeline = Pipeline()
app = FastAPI(title="Extraction corpus Massa/Français (client des modèles Kaggle)")


def check_key(x_api_key: str = Header(default="")):
    if settings.local_api_key and x_api_key != settings.local_api_key:
        raise HTTPException(status_code=401, detail="Clé API invalide")


@app.get("/health")
def health():
    h = pipeline.health()
    return {"ready": all(h.values()), **h}


@app.get("/info", dependencies=[Depends(check_key)])
def info():
    return {
        "vision": {"backend": settings.vision_backend, "url": settings.vision_api_url, "task": settings.vision_task},
        "llm": {"backend": settings.llm_backend, "url": settings.llm_api_url, "model": settings.llm_model_id},
        "columns": COLUMNS,
    }


@app.post("/extract", response_model=ExtractResponse, dependencies=[Depends(check_key)])
def extract(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    page_offset: int = Form(0),
    page_number: Optional[int] = Form(None),
    task: Optional[str] = Form(None),
    include_raw: bool = Form(False),
):
    rows, errors, raw, n = pipeline.process_file(file.file.read(), file.filename or "", pages,
                                                 page_offset, page_number, task, include_raw)
    return ExtractResponse(n_pages=n, n_rows=len(rows), rows=rows, errors=errors, raw_ocr=raw or None)


@app.post("/extract/xlsx", dependencies=[Depends(check_key)])
def extract_xlsx(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    page_offset: int = Form(0),
    page_number: Optional[int] = Form(None),
    task: Optional[str] = Form(None),
):
    """PDF/image -> fichier Excel (.xlsx) avec les colonnes massa, francais, pagesource, validation."""
    rows, _, _, _ = pipeline.process_file(file.file.read(), file.filename or "", pages,
                                          page_offset, page_number, task, False)
    return Response(rows_to_xlsx_bytes(rows),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=corpus_massa.xlsx"})


@app.post("/extract/csv", dependencies=[Depends(check_key)])
def extract_csv(
    file: UploadFile = File(...),
    pages: Optional[str] = Form(None),
    page_offset: int = Form(0),
    page_number: Optional[int] = Form(None),
    task: Optional[str] = Form(None),
):
    rows, _, _, _ = pipeline.process_file(file.file.read(), file.filename or "", pages,
                                          page_offset, page_number, task, False)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS)
    w.writeheader()
    w.writerows(rows)
    return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=corpus_massa.csv"})


@app.post("/ocr", dependencies=[Depends(check_key)])
def ocr_only(file: UploadFile = File(...), task: Optional[str] = Form(None)):
    """Debug : vision seule."""
    img = Image.open(io.BytesIO(file.file.read())).convert("RGB")
    return {"text": pipeline.ocr(img, task)}


@app.post("/structure", dependencies=[Depends(check_key)])
def structure_only(req: StructureRequest):
    """Debug : LLM seul sur du texte déjà extrait."""
    return {"rows": pipeline.structure(req.raw_text, req.page_number)}