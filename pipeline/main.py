#!/usr/bin/env python3
"""
main.py
-------
Pipeline complet : fichier (.pdf ou .txt) -> extraction LLM -> fichier .xlsx

Le fichier de sortie ne contient que 2 colonnes :
    Français | Traduction (arabe tchadien)

Usage :
    python3 main.py input.pdf output.xlsx
    python3 main.py input.txt output.xlsx --config config.yaml
    python3 main.py input.pdf output.xlsx --max-chunks 2   # test rapide
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.read_input import read_input_file
from src.llm_extract import ProviderPool, extract_entries_via_llm
from src.build_xlsx import records_to_dataframe, dataframe_to_xlsx


def load_config(path):
    import yaml
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Pipeline dictionnaire -> xlsx")
    parser.add_argument("input_file", help="Fichier .pdf ou .txt en entrée")
    parser.add_argument("output_xlsx", help="Fichier .xlsx de sortie")
    parser.add_argument("--config", default="config.yaml", help="Fichier de config des providers LLM")
    parser.add_argument("--max-chunks", type=int, default=None, help="Limiter le nombre de chunks (debug)")
    args = parser.parse_args()

    print(f"[1/4] Lecture de {args.input_file} ...")
    raw_text = read_input_file(args.input_file)
    print(f"      -> {len(raw_text)} caractères lus")

    print(f"[2/4] Chargement de la config providers depuis {args.config} ...")
    cfg = load_config(args.config)
    pool = ProviderPool(cfg["providers"], cfg.get("settings"))

    print(f"[3/4] Extraction structurée via LLM ...")

    def progress(i, total, n_in_chunk, error):
        status = f"OK (+{n_in_chunk} entrées)" if not error else f"ERREUR: {error}"
        print(f"      chunk {i}/{total} -> {status}")

    records, stats = extract_entries_via_llm(
        raw_text, pool, max_chunks=args.max_chunks, progress_cb=progress
    )
    print(
        f"      -> {stats['n_entries_uniques']} entrées uniques "
        f"({stats['n_entries_bruts']} brutes, {stats['n_chunk_errors']} chunks en erreur)"
    )

    print(f"[4/4] Écriture du fichier xlsx ...")
    df = records_to_dataframe(records)
    dataframe_to_xlsx(df, args.output_xlsx)
    print(f"      -> Sauvegardé : {args.output_xlsx}")


if __name__ == "__main__":
    main()
