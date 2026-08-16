"""
src/read_input.py
------------------
Étape 0 du pipeline : lit un fichier d'entrée (.pdf ou .txt/.md) et
renvoie le texte brut à structurer.

Pour les PDF :
- Extrait le texte "normal" de chaque page
- Détecte aussi les tableaux et les reformate en lignes "cellule1 : cellule2 : ..."
  pour que le LLM (qui comprend le format "clé : valeur") puisse les traiter
  de la même façon que les listes à puces.
"""

import os


def read_input_file(path: str) -> str:
    """Point d'entrée unique : détecte le type de fichier et lit le texte brut."""
    ext = os.path.splitext(path)[1].lower()

    if ext == ".pdf":
        return _read_pdf(path)
    elif ext in (".txt", ".md"):
        return _read_txt(path)
    else:
        raise ValueError(
            f"Format non supporté: '{ext}'. Utilisez un fichier .pdf ou .txt"
        )


def _read_txt(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _read_pdf(path: str) -> str:
    import pdfplumber

    text_parts = []

    with pdfplumber.open(path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            # 1) Texte "normal" de la page (listes, paragraphes, etc.)
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text)

            # 2) Tableaux détectés -> reformatés en lignes "clé : valeur"
            try:
                tables = page.extract_tables()
            except Exception:
                tables = []

            for table in tables:
                for row in table:
                    cells = [(c or "").strip() for c in row]
                    cells = [c for c in cells if c]
                    if len(cells) >= 2:
                        text_parts.append(" : ".join(cells))
                    elif len(cells) == 1:
                        text_parts.append(cells[0])

    full_text = "\n".join(text_parts)

    if not full_text.strip():
        raise ValueError(
            f"Aucun texte extrait de '{path}'. "
            "Le PDF est peut-être scanné (image) et nécessiterait une OCR."
        )

    return full_text
