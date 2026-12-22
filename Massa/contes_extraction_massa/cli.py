"""Extraction en ligne de commande, sans lancer l'API. Sortie Excel par défaut.
Exemples :
  python cli.py corpus.pdf --pages 1-5
  python cli.py corpus.pdf --pages 1 --raw
"""
import argparse
import os

import pandas as pd

from api.pipeline import COLUMNS, Pipeline, save_xlsx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--pages", default=None, help="ex: 1-3,5")
    ap.add_argument("--page-offset", type=int, default=0)
    ap.add_argument("--page-number", type=int, default=None, help="pour une image seule")
    ap.add_argument("--task", default=None, help="ocr | table")
    ap.add_argument("--out", default="outputs/corpus_massa.xlsx", help=".xlsx (défaut) ou .csv")
    ap.add_argument("--raw", action="store_true", help="écrit le texte brut lu par Vision dans outputs/raw_vision.txt")
    a = ap.parse_args()

    p = Pipeline()
    print("Santé des serveurs distants :", p.health())
    with open(a.file, "rb") as f:
        rows, errors, raw, n = p.process_file(f.read(), a.file, a.pages, a.page_offset,
                                              a.page_number, a.task, include_raw=a.raw)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    if a.raw:
        with open("outputs/raw_vision.txt", "w", encoding="utf-8") as g:
            for k, v in raw.items():
                g.write(f"===== PAGE {k} =====\n{v}\n\n")
        print("Texte Vision écrit dans outputs/raw_vision.txt")
    if a.out.lower().endswith(".csv"):
        pd.DataFrame(rows, columns=COLUMNS).to_csv(a.out, index=False, encoding="utf-8-sig")
    else:
        save_xlsx(rows, a.out)
    print(f"{n} pages | {len(rows)} lignes | erreurs: {errors or 'aucune'} -> {a.out}")


if __name__ == "__main__":
    main()