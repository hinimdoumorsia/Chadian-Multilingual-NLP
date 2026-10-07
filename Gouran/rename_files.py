import os

DOSSIER = r"C:\Users\Alif computer\Desktop\projet technologie web\Tchad-langue-project\Chadian-Arabic-NLP\Gouran\pdf_Gouran"

def renommer_fichiers():
    if not os.path.exists(DOSSIER):
        print(f"Erreur : Le dossier '{DOSSIER}' n'existe pas.")
        return

    compteur = 0

    for nom_fichier in os.listdir(DOSSIER):
        if not nom_fichier.endswith(".pdf"):
            continue

        nouveau_nom = None

        # Gestion des différentes variantes de "Français" / "Francais"
        if "Français" in nom_fichier:
            nouveau_nom = nom_fichier.replace("Français", "French")
        elif "Francais" in nom_fichier:
            nouveau_nom = nom_fichier.replace("Francais", "French")

        if nouveau_nom and nouveau_nom != nom_fichier:
            ancien_chemin = os.path.join(DOSSIER, nom_fichier)
            nouveau_chemin = os.path.join(DOSSIER, nouveau_nom)

            os.rename(ancien_chemin, nouveau_chemin)
            print(f"Renommé : {nom_fichier} -> {nouveau_nom}")
            compteur += 1

    print(f"\nOpération terminée. Total de fichiers renommés : {compteur}")

if __name__ == "__main__":
    renommer_fichiers()