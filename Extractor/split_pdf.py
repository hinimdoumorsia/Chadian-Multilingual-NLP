"""
split_pdf.py
------------
Divise un PDF en plusieurs fichiers (2 pages par fichier).
Exécution : python split_pdf.py
"""

import os
from PyPDF2 import PdfReader, PdfWriter

# === CHEMIN DU FICHIER ===
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PDF_PATH = os.path.join(BASE_DIR, "Gouran", "Dictionnaire-Dazaga_2023.pdf")
OUTPUT_DIR = os.path.join(BASE_DIR, "Gouran", "pdf_Gouran")
# === CRÉER LE DOSSIER DE SORTIE ===
os.makedirs(OUTPUT_DIR, exist_ok=True)

# === LIRE LE PDF ===
reader = PdfReader(PDF_PATH)
total_pages = len(reader.pages)
print(f"📄 Nombre total de pages : {total_pages}")

# === DIVISER EN GROUPES DE 2 PAGES ===
pages_par_fichier = 2
nb_fichiers = (total_pages + pages_par_fichier - 1) // pages_par_fichier

for i in range(nb_fichiers):
    writer = PdfWriter()
    
    debut = i * pages_par_fichier
    fin = min(debut + pages_par_fichier, total_pages)
    
    for j in range(debut, fin):
        writer.add_page(reader.pages[j])
    
    # Nom du fichier : dictionnaire_visuel_part_001.pdf
    nom_fichier = f"Dictionnaire-Dazaga-Français_{i+1:03d}.pdf"
    chemin_sortie = os.path.join(OUTPUT_DIR, nom_fichier)
    
    with open(chemin_sortie, "wb") as f:
        writer.write(f)
    
    print(f"✅ {nom_fichier} : pages {debut+1} à {fin}")

print(f"\n📁 Fichiers générés dans : {OUTPUT_DIR}")
print(f"   {nb_fichiers} fichiers au total")
