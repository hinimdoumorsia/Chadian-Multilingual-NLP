# Écosystème IA pour les langues tchadiennes

![Illustration du projet](<pipeline/image/Tchadien-Languages-NLP _ innovation multilingue.png>)


## À propos du projet

Ce projet vise à construire un écosystème d'intelligence artificielle dédié aux langues tchadiennes, en développant les ressources linguistiques et les outils nécessaires à leur intégration dans les technologies modernes.

Notre travail consiste à **collecter**, **extraire**, **nettoyer**, **normaliser** et structurer des données linguistiques, puis à les exploiter pour développer des modèles d'intelligence artificielle : systèmes de traduction automatique, grands modèles de langage (LLM), outils de reconnaissance et de synthèse vocale, ainsi que des API accessibles aux chercheurs et aux développeurs.

Les langues actuellement ciblées sont le **Kanembou** (environ 1 388 lignes), le **Gouran**(4 909 lignes), **l'arabe tchadien** (10 000 lignes) et le **Massa** (40 000 lignes). Ces volumes sont indicatifs et évoluent continuellement avec l'enrichissement et la validation des données. D'autres langues seront progressivement intégrées.

Cette initiative répond au manque de ressources numériques pour les langues tchadiennes, encore peu représentées dans les modèles d'intelligence artificielle existants. Notre objectif est de fournir des ressources et des infrastructures techniques permettant aux chercheurs et aux développeurs de concevoir des solutions adaptées aux réalités locales, notamment dans les domaines de la **santé**, de **l'éducation**, de **l'agriculture** et des **services numériques**.

Le projet est ouvert aux contributions des chercheurs, développeurs, linguistes et locuteurs natifs souhaitant participer à la collecte, à la préparation des données et au développement de modèles.

**Construire les ressources linguistiques d'aujourd'hui pour développer l'intelligence artificielle tchadienne de demain.**

**Ressources :** [DeepIAChad – Hugging Face](https://huggingface.co/datasets/DeepIAChad/TCHADIEN_DATA_LANGUES)


## Documentation officielle
Pour accéder à la documentation technique complète du projet, suivez ce lien : 
[Chadian Arabic NLP Documentation](https://chadian-arabic-nlp.readthedocs.io/en/latest/)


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

# Pipeline-v2 — Extraction & Consolidation du Dictionnaire Tchadien-Arabe

Ce dossier fait partie du projet **Chadian-Arabic-NLP**, et couvre l'étape
d'**extraction page par page** du dictionnaire SIL Tchad, puis sa
**consolidation en un seul fichier final** prêt pour l'entraînement /
l'analyse NLP.

```
Chadian-Arabic-NLP/
└── pipeline-v2/
    ├── app.py                     ← interface web JSON → Excel (FastAPI)
    ├── concatener_pages.py        ← script de fusion des fichiers page_X_X.xlsx
    ├── output/
    │   ├── page_1_1.xlsx
    │   ├── page_2_2.xlsx
    │   ├── ...
    │   ├── page_79_79.xlsx
    │   └── dictionnaire_complet.xlsx   ← généré par concatener_pages.py
    └── README.md                  ← ce fichier
```

---

## 1. Vue d'ensemble du pipeline

Le pipeline se déroule en **3 étapes** :

1. **Extraction manuelle/LLM** : chaque page scannée du dictionnaire SIL
   Tchad est transformée en JSON structuré (`francais`, `arabe_tchadien`,
   `source`, `page`).
2. **Génération Excel par page** (`app.py`) : le JSON de chaque page est
   collé dans l'interface web, qui génère un fichier `page_X_Y.xlsx` dans
   `output/`.
3. **Concaténation finale** (`concatener_pages.py`) : tous les fichiers
   `page_X_Y.xlsx` du dossier `output/` sont fusionnés en un seul fichier
   `dictionnaire_complet.xlsx`.

```
JSON par page  →  app.py (interface web)  →  page_X_Y.xlsx (un par page)
                                                     │
                                                     ▼
                                        concatener_pages.py
                                                     │
                                                     ▼
                                      dictionnaire_complet.xlsx (fichier final)
```

---

## 2. `app.py` — Interface web JSON → Excel

Petite application **FastAPI** avec une seule page HTML :

- L'utilisateur colle le JSON structuré d'une page du dictionnaire.
- Le format attendu est :

```json
{
  "entries": [
    {"francais": "avoir honte", "arabe_tchadien": "aab", "source": "SIL_Tchad", "page": 1},
    {"francais": "avoir honte", "arabe_tchadien": "yiʼiib", "source": "SIL_Tchad", "page": 1},
    {"francais": "refuser", "arabe_tchadien": "aba", "source": "SIL_Tchad", "page": 1}
  ]
}
```

- Chaque entrée devient une **ligne** du fichier Excel, avec 4 colonnes :
  `francais`, `arabe_tchadien`, `source`, `page`.
- **Important** : si plusieurs mots en arabe tchadien correspondent au même
  mot français (synonymes/variantes), ils sont **tous gardés comme lignes
  séparées** (rien n'est fusionné ni supprimé) — c'est visible dans
  l'exemple ci-dessus avec "avoir honte" → `aab` et `yiʼiib`.
- Le nom du fichier généré est automatique : `page_<min>_<max>.xlsx`,
  où `<min>` et `<max>` sont déduits du champ `page` des entrées envoyées.
  Par exemple, un envoi contenant uniquement des entrées de la page 5
  donne `page_5_5.xlsx`.
- Le fichier est sauvegardé dans `output/`, puis téléchargeable directement
  depuis le navigateur.

**Lancer l'application :**
```bash
pip install fastapi uvicorn pandas openpyxl python-multipart
python app.py
```
Puis ouvrir `http://127.0.0.1:8000` dans le navigateur.

---

## 3. Dossier `output/`

Ce dossier contient :

- **Un fichier Excel par page traitée** : `page_1_1.xlsx`, `page_2_2.xlsx`,
  ..., `page_79_79.xlsx` (79 fichiers pour un dictionnaire de 79 pages).
- Chaque fichier a la structure suivante :

| francais    | arabe_tchadien | source    | page |
|-------------|-----------------|-----------|------|
| avoir honte | aab             | SIL_Tchad | 1    |
| avoir honte | yiʼiib          | SIL_Tchad | 1    |
| refuser     | aba             | SIL_Tchad | 1    |

- Une fois tous les fichiers générés, le script `concatener_pages.py`
  crée dans ce même dossier le fichier final **`dictionnaire_complet.xlsx`**.

---

## 4. `concatener_pages.py` — Fusion en un seul fichier

Ce script parcourt le dossier `output/`, retrouve tous les fichiers
`page_X_Y.xlsx`, les trie **numériquement** par numéro de page (pas
alphabétiquement — pour éviter que `page_10` passe avant `page_2`), puis
les concatène en un seul DataFrame pandas, sauvegardé en Excel.

```python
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
```

**Comment ça fonctionne, étape par étape :**

1. `glob.glob(FILE_PATTERN)` liste tous les fichiers correspondant au motif
   `page_*_*.xlsx` dans `output/`.
2. `extract_page_number()` extrait le **premier** numéro dans le nom du
   fichier (`page_12_12.xlsx` → `12`) via une regex, pour permettre un tri
   **numérique** correct (sinon un tri alphabétique classique placerait
   `page_10_10` avant `page_2_2`, ce qui casserait l'ordre des pages du
   dictionnaire).
3. Chaque fichier Excel est lu avec `pandas.read_excel()`, son nombre de
   lignes est affiché en console pour vérification (`✓ page_5_5.xlsx : 71
   lignes`).
4. Tous les DataFrames sont fusionnés avec `pd.concat(..., ignore_index=True)`
   : les lignes sont simplement empilées les unes après les autres, dans
   l'ordre des pages, et réindexées de 0 à N-1.
5. Le résultat est sauvegardé dans `dictionnaire_complet.xlsx`, à la racine
   du dossier `output/`.

**Lancer le script :**
```bash
pip install pandas openpyxl
python concatener_pages.py
```

---

## 5. Résultat obtenu sur ton dataset

Après exécution sur les 79 pages du dictionnaire SIL Tchad, le fichier
`dictionnaire_complet.xlsx` contient :

- **7 320 lignes** (entrées lexicales), **4 colonnes**.
- Aucune valeur manquante (`Non-Null Count` = 7320 pour les 4 colonnes).
- Colonnes et types :

| Colonne          | Type     | Description                                  |
|------------------|----------|-----------------------------------------------|
| `francais`       | `object` | Mot ou expression en français                |
| `arabe_tchadien` | `object` | Transcription en arabe tchadien (latin)       |
| `source`         | `object` | Origine de l'entrée (ex: `SIL_Tchad`)         |
| `page`           | `int64`  | Numéro de page d'origine dans le dictionnaire |

Aperçu des premières lignes :

| # | francais    | arabe_tchadien | source    | page |
|---|-------------|-----------------|-----------|------|
| 0 | avoir honte | aab             | SIL_Tchad | 1    |
| 1 | avoir honte | yiʼiib          | SIL_Tchad | 1    |
| 2 | refuser     | aba             | SIL_Tchad | 1    |
| 3 | refuser     | yaaba           | SIL_Tchad | 1    |
| 4 | refuser     | aaba            | SIL_Tchad | 1    |

Ce fichier est maintenant la **source de vérité consolidée** du dictionnaire
français ↔ arabe tchadien, prête à être intégrée dans le dataset
`Chadian-Arabic-NLP` ou réutilisée pour construire le pipeline bilingue
`Chadian-Arabic-NLP` (avec les 4 colonnes `francais | arabe_tchadien
(translitération latine) | ecriture_arabe (script arabe source) |
arabe_litteraire (فصحى générée par LLM)`).

---

## 6. Prochaines étapes possibles

- Ajouter une colonne `ecriture_arabe` (script arabe source) et
  `arabe_litteraire` (généré par LLM) pour aligner ce fichier avec la
  structure à 4 colonnes du `gulmu-dict-pipeline`.
- Dédupliquer les lignes strictement identiques (même français + même
  arabe tchadien + même page) si besoin, tout en gardant les vrais
  synonymes/variantes.
- Exporter en `.csv` ou `.jsonl` pour l'intégration directe au dataset
  Hugging Face `GulMu-LLM`.


## Licence

Proprietary License – All Rights Reserved

**NB:** Le contenu de ce projet ne peut être publié, copié, partagé ou redistribué sans l’autorisation préalable du mainteneur. Les contributions au projet restent autorisées.
