"""
src/build_xlsx.py
------------------
Étape finale du pipeline : transforme la liste d'entrées extraites en
DataFrame propre, puis en fichier .xlsx avec 2 colonnes SEULEMENT :

    Français | Traduction (arabe tchadien)

CLI :
    python3 src/build_xlsx.py data/processed/extracted.csv output/dictionnaire.xlsx

Module :
    from src.build_xlsx import records_to_dataframe, dataframe_to_xlsx
"""

import sys
import pandas as pd


COLUMNS = ['francais', 'arabe_tchadien']
COLUMN_HEADERS = {'francais': 'Français', 'arabe_tchadien': 'Traduction (arabe tchadien)'}
COLUMN_WIDTHS = {'A': 32, 'B': 42}


def records_to_dataframe(records):
    """records: liste de dicts {francais, arabe_tchadien}"""
    rows = []
    for r in records:
        rows.append({
            'francais': r.get('francais', ''),
            'arabe_tchadien': r.get('arabe_tchadien', ''),
        })
    df = pd.DataFrame(rows, columns=COLUMNS)
    df = df.rename(columns=COLUMN_HEADERS)
    return df


def dataframe_to_xlsx(df, out_path, sheet_name='Dictionnaire'):
    with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        ws = writer.sheets[sheet_name]
        for col, w in COLUMN_WIDTHS.items():
            ws.column_dimensions[col].width = w
        # En-têtes en gras
        for cell in ws[1]:
            cell.font = cell.font.copy(bold=True)
    return out_path


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 src/build_xlsx.py <extracted.csv> <dictionnaire.xlsx>")
        sys.exit(1)
    csv_path, out_path = sys.argv[1], sys.argv[2]
    df_in = pd.read_csv(csv_path)
    records = df_in.to_dict('records')
    df = records_to_dataframe(records)
    dataframe_to_xlsx(df, out_path)
    print(f"Lignes : {len(df)}")
    print(f"Sauvegardé -> {out_path}")
