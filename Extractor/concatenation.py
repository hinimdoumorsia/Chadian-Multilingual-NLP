import pandas as pd
import os

# Dossier contenant les fichiers Excel
folder_path = r"excel_file"

# Générer la liste exacte des noms de fichiers de 003 à 038
file_names = [f"dict_Gouran-French_{i:03d}.xlsx" for i in range(3, 39)]

dfs = []

for file_name in file_names:
    file_path = os.path.join(folder_path, file_name)
    if os.path.exists(file_path):
        print(f"Chargement : {file_name}")
        df = pd.read_excel(file_path)
        dfs.append(df)
    else:
        print(f"Attention : Le fichier {file_name} n'existe pas dans le dossier.")

# Concaténation de tous les DataFrames
if dfs:
    combined_df = pd.concat(dfs, ignore_index=True)
    
    # Chemin de sortie
    output_path = os.path.join(folder_path, "dict_Gouran-French-english_valide.xlsx")
    
    # Sauvegarde dans le fichier final
    combined_df.to_excel(output_path, index=False)
    print(f"\nConcaténation terminée avec succès !")
    print(f"Fichier généré : {output_path}")
else:
    print("Aucun fichier n'a été trouvé.")