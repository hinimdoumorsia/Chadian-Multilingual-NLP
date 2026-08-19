"""
Script pour concaténer tous les fichiers page_X_X.xlsx d'un dossier
en un seul fichier Excel final.

Utilisation :
    1. Installe les dépendances si besoin :
       pip install pandas openpyxl

    2. Modifie la variable INPUT_FOLDER si besoin (déjà pré-remplie
       avec ton chemin), puis lance :
       python concatener_pages.py
"""

import re
import glob
import os
import pandas as pd

# ------------------------------------------------------------------
# CONFIGURATION - modifie si besoin
# ------------------------------------------------------------------
INPUT_FOLDER = r"C:\Users\Alif computer\Desktop\projet technologie web\Tchad-langue-project\Chadian-Arabic-NLP\pipeline-v2\output"
OUTPUT_FILE = os.path.join(INPUT_FOLDER, "dictionnaire_complet.xlsx")

# Pattern des fichiers à concaténer : page_1_1.xlsx, page_2_2.xlsx, ..., page_79_79.xlsx
FILE_PATTERN = os.path.join(INPUT_FOLDER, "page_*_*.xlsx")


def extract_page_number(filepath):
    """Extrait le premier numéro de page du nom de fichier pour trier correctement
    (évite un tri alphabétique où page_10 viendrait avant page_2)."""
    filename = os.path.basename(filepath)
    match = re.search(r"page_(\d+)_(\d+)\.xlsx", filename)
    if match:
        return int(match.group(1))
    return float("inf")  # fichiers non conformes en fin de liste


def main():
    files = glob.glob(FILE_PATTERN)

    if not files:
        print(f"Aucun fichier trouvé avec le pattern : {FILE_PATTERN}")
        return

    # Tri numérique par page (page_1_1, page_2_2, ..., page_79_79)
    files = sorted(files, key=extract_page_number)

    print(f"{len(files)} fichiers trouvés. Concaténation en cours...\n")

    all_dataframes = []
    total_rows = 0

    for filepath in files:
        filename = os.path.basename(filepath)
        try:
            df = pd.read_excel(filepath)
            n_rows = len(df)
            total_rows += n_rows
            all_dataframes.append(df)
            print(f"  ✓ {filename} : {n_rows} lignes")
        except Exception as e:
            print(f"  ✗ ERREUR sur {filename} : {e}")

    if not all_dataframes:
        print("\nAucune donnée n'a pu être lue. Arrêt.")
        return

    # Concaténation de tous les DataFrames (ignore_index pour renuméroter les lignes)
    final_df = pd.concat(all_dataframes, ignore_index=True)

    # Sauvegarde du fichier final
    final_df.to_excel(OUTPUT_FILE, index=False)

    print(f"\n✅ Terminé ! {total_rows} lignes au total.")
    print(f"Fichier créé : {OUTPUT_FILE}")


if __name__ == "__main__":
    main()