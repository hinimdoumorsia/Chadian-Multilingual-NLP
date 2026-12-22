from typing import List, Optional
from pydantic import BaseModel


class Row(BaseModel):
    massa: str = ""
    francais: str = ""
    pagesource: str = ""
    validation: str = ""


class ExtractResponse(BaseModel):
    n_pages: int
    n_rows: int
    rows: List[Row]
    errors: List[str] = []
    raw_ocr: Optional[dict] = None


class StructureRequest(BaseModel):
    raw_text: str
    page_number: Optional[int] = None
