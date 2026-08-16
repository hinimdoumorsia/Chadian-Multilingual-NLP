# Dictionnaire Français ↔ Arabe Tchadien

![Illustration du projet](pipeline/image/IMAGE-DESC.png)

## À propos du projet

Ce projet vise à construire, structurer et diffuser un **dictionnaire numérique bilingue français / arabe tchadien**, à partir de documents bruts (PDF, texte) transformés automatiquement en base de données propre grâce à un pipeline d'extraction assisté par LLM.

L'objectif est de préserver et de rendre accessible ce patrimoine linguistique, tout en offrant un outil simple d'utilisation : on dépose un fichier, on récupère une liste structurée de correspondances français / arabe tchadien, prête à l'usage (recherche, apprentissage, réutilisation dans d'autres outils).

## Fonctionnalités

- Lecture de fichiers **PDF** ou **texte brut**
- Extraction et structuration automatique des entrées via un LLM
- Fusion des variantes/synonymes de traduction
- Export final en **.xlsx** (2 colonnes : Français / Traduction en arabe tchadien)
- Interface web locale (Flask) pour déposer un fichier et récupérer le résultat sans ligne de commande

## Contribuer au projet

Ce projet est **ouvert aux contributeurs volontaires** : amélioration du pipeline d'extraction, correction de bugs, amélioration de l'interface, ajout de nouvelles fonctionnalités (OCR pour les PDF scannés, support d'autres formats, etc.) sont les bienvenus.

Pour contribuer :
1. Fork le dépôt
2. Crée une branche pour ta modification
3. Propose une *pull request* avec une description claire des changements

Les suggestions et retours sont également les bienvenus via les *issues*.

## ⚠️ À propos du dataset

**Le dataset (les données lexicales elles-mêmes) n'est pas rendu public.** Il reste privé et n'est pas inclus dans ce dépôt. Ce projet partage uniquement le **code du pipeline** (extraction, structuration, export) — pas le contenu du dictionnaire.

Toute personne souhaitant contribuer au code peut le faire librement ; l'accès aux données reste, lui, restreint.

## Installation

```bash
git clone <url-du-depot>
cd pipeline
pip install -r requirements.txt
cp .env.example .env   # puis ajoute tes clés API dans .env
```

## Utilisation

**Interface web (recommandé) :**
```bash
python3 app.py
```
Puis ouvre `http://127.0.0.1:5000` dans ton navigateur.

**Ligne de commande :**
```bash
python3 main.py mon_fichier.pdf sortie.xlsx --config config.yaml
```

## Structure du projet

```
pipeline/
├── app.py                  # Interface web Flask
├── main.py                 # Version ligne de commande
├── templates/
│   └── index.html          # Page de dépôt de fichier
├── src/
│   ├── read_input.py       # Lecture PDF / texte
│   ├── llm_extract.py      # Extraction structurée via LLM
│   ├── build_xlsx.py       # Génération du fichier .xlsx
│   └── config.py           # Chargement de la configuration
├── image/
│   └── image-desc.png      # Illustration du projet (README)
├── .env.example
├── config.example.yaml
└── requirements.txt
```

## Licence

À définir par le mainteneur du projet.
