# Gouran Extractor

Pipeline Python d'extraction automatique d'un dictionnaire **Gouran – Français – Anglais** à partir de fichiers PDF.

Le script principal est :

```text
Extractor/
└── gouran_extract.py
```

Le pipeline réalise les étapes suivantes :

```text
PDF
 │
 ├── texte natif du PDF
 │       ou
 │   Tesseract OCR
 │       ou
 │   modèle Vision Groq
 │
 ▼
Texte brut
 │
 ▼
LLM Groq
 │
 ▼
JSON structuré
 │
 ▼
Fichier Excel (.xlsx)
```

Le résultat final contient les colonnes :

```text
Gouran | French | English
```

Le script accepte actuellement des PDF de **2 pages maximum**.

---

# 1. Structure recommandée du projet

Place le script dans le dossier `Extractor` :

```text
mon-projet/
│
├── Extractor/
│   └── gouran_extract.py
│
├── excel_file/
│   └── ...
│
├── .env
└── .env.example
```

Le fichier `.env` doit être placé dans le même environnement de travail que celui depuis lequel le script est exécuté.

---

# 2. Créer l'environnement de travail

Il est recommandé d'utiliser un environnement virtuel Python pour toutes les dépendances du projet.

Depuis la racine du projet :

## Windows

```bash
python -m venv .venv
```

Activation :

```bash
.venv\Scripts\activate
```

## Linux / macOS

```bash
python3 -m venv .venv
```

Activation :

```bash
source .venv/bin/activate
```

Une fois activé, toutes les bibliothèques installées seront disponibles dans cet environnement.

---

# 3. Installer les bibliothèques Python

Avec l'environnement virtuel activé :

```bash
pip install pymupdf pillow pytesseract groq openpyxl python-dotenv
```

Les principales bibliothèques utilisées sont :

| Bibliothèque | Rôle |
|---|---|
| `pymupdf` | Lecture du PDF et rendu des pages en images |
| `Pillow` | Manipulation des images |
| `pytesseract` | Utilisation de Tesseract OCR |
| `groq` | Communication avec l'API Groq |
| `openpyxl` | Création du fichier Excel |
| `python-dotenv` | Chargement des clés API depuis `.env` |

---

# 4. Installer Tesseract OCR

Tesseract est nécessaire si tu utilises les modes `ocr` ou certains cas du mode `auto`.

## Windows

Installer Tesseract depuis :

https://github.com/UB-Mannheim/tesseract/wiki

Pendant l'installation, il faut également disposer des langues nécessaires, notamment :

```text
fra
eng
```

Si Tesseract n'est pas automatiquement accessible depuis le terminal, ajoute son dossier d'installation au `PATH` Windows.

## Ubuntu / Debian

```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng
```

## Vérifier l'installation

```bash
tesseract --version
```

---

# 5. Configurer les clés API Groq

Le script utilise une ou plusieurs clés API Groq.

Crée un fichier :

```text
.env
```

à la racine du projet.

Exemple :

```env
GROQ_API_KEY_1=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx
GROQ_API_KEY_2=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx
```

Une troisième clé est également acceptée :

```env
GROQ_API_KEY_3=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx
```

Le script accepte aussi une seule clé :

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxx
```

Il recherche les variables suivantes :

```text
GROQ_API_KEY
GROQ_API_KEY_1
GROQ_API_KEY_2
GROQ_API_KEY_3
```

Les clés sont chargées automatiquement depuis `.env`.

**Ne jamais publier le fichier `.env` sur GitHub.**

Ajoute par exemple :

```gitignore
.env
.venv/
__pycache__/
```

---

# 6. Choix des modèles

Le script sélectionne automatiquement les modèles Groq disponibles.

## Modèles texte préférés

Le script essaie notamment :

```text
openai/gpt-oss-120b
llama-3.3-70b-versatile
qwen/qwen3.8-27b
qwen/qwen3.6-27b
openai/gpt-oss-20b
llama-3.1-8b-instant
```

## Modèles Vision préférés

Pour le mode `vision`, il essaie notamment :

```text
qwen/qwen3.8-27b
qwen/qwen3.6-27b
meta-llama/llama-4-scout-17b-16e-instruct
meta-llama/llama-4-maverick-17b-128e-instruct
```

Le script vérifie les modèles disponibles sur Groq au lancement.

---

# 7. Forcer un modèle particulier

Il est possible de choisir explicitement les modèles dans `.env`.

Exemple :

```env
GROQ_MODEL=openai/gpt-oss-120b
GROQ_VISION_MODEL=qwen/qwen3.8-27b
```

Dans ce cas, le script utilisera directement les modèles indiqués.

---

# 8. Lancer le script

Depuis la racine du projet :

```bash
python Extractor/gouran_extract.py chemin/vers/mon.pdf
```

Exemple :

```bash
python Extractor/gouran_extract.py dict_Gouran-Français_003.pdf
```

Le script recherche le PDF indiqué, extrait son contenu, le structure avec le LLM Groq puis crée le fichier Excel.

---

# 9. Mode `auto` — mode par défaut

Commande :

```bash
python Extractor/gouran_extract.py mon.pdf
```

C'est le mode par défaut.

Il essaie d'abord de récupérer directement le texte présent dans le PDF.

Si le texte récupéré est insuffisant, le script passe à l'OCR Tesseract.

Schéma :

```text
PDF
 │
 ▼
Texte natif ?
 │
 ├── Oui → utilisation du texte
 │
 └── Non / insuffisant
          ↓
       Tesseract OCR
          ↓
        Texte
```

---

# 10. Mode `native`

Commande :

```bash
python Extractor/gouran_extract.py mon.pdf --mode native
```

Ce mode force l'utilisation du texte déjà présent dans le PDF.

Il est adapté aux PDF contenant réellement du texte sélectionnable.

---

# 11. Mode `ocr`

Commande :

```bash
python Extractor/gouran_extract.py mon.pdf --mode ocr
```

Ce mode force l'utilisation de **Tesseract OCR**.

Le pipeline transforme les pages PDF en images, découpe les pages en colonnes puis applique Tesseract sur chaque colonne.

Schéma :

```text
PDF
 ↓
Image
 ↓
Découpage en colonnes
 ↓
Tesseract
 ↓
Texte OCR
 ↓
LLM Groq
 ↓
Excel
```

---

# 12. Mode `vision`

Commande :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision
```

Dans ce mode, l'OCR est réalisé par un **modèle Vision Groq**.

Le script :

1. transforme chaque page PDF en image ;
2. découpe la page en deux colonnes par défaut ;
3. envoie chaque colonne au modèle Vision ;
4. demande au modèle de retranscrire fidèlement le texte ;
5. récupère le texte ;
6. envoie ensuite ce texte au LLM Groq pour la structuration.

Schéma :

```text
PDF
 ↓
Image
 ↓
Découpage en colonnes
 ↓
Modèle Vision Groq
 ↓
Texte OCR
 ↓
LLM Groq
 ↓
JSON
 ↓
Excel
```

Ce mode est particulièrement intéressant pour les caractères spéciaux du Gouran comme :

```text
ŋ ã ɛ ɔ ɪ ʊ î ô
```

---

# 13. Modifier le nombre de colonnes

Par défaut, le script considère que le dictionnaire possède **2 colonnes**.

Il est possible de modifier cela avec :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --columns 2
```

Pour un PDF à trois colonnes :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --columns 3
```

Le découpage est réalisé directement par le programme Python avant l'OCR.

---

# 14. Choisir un dossier de sortie

Par défaut, le fichier Excel est créé dans :

```text
Extractor/excel_file/
```

Le dossier est créé automatiquement s'il n'existe pas.

Pour choisir un autre dossier :

```bash
python Extractor/gouran_extract.py mon.pdf --out ./resultats
```

Exemple :

```text
resultats/
└── mon.xlsx
```

---

# 15. Sauvegarder également le texte OCR

Tu peux demander au programme de sauvegarder le texte obtenu avant la structuration :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --save-text
```

Le dossier de sortie contiendra alors :

```text
excel_file/
├── mon.xlsx
└── mon_ocr.txt
```

Le fichier `.txt` contient le texte brut obtenu après la lecture/OCR du PDF.

---

# 16. Sortie Excel

Le fichier Excel porte automatiquement le même nom que le PDF.

Par exemple :

```text
dict_Gouran-Français_003.pdf
```

produit :

```text
excel_file/
└── dict_Gouran-Français_003.xlsx
```

La feuille Excel s'appelle :

```text
Dictionnaire
```

Elle contient :

| Gouran | French | English |
|---|---|---|
| aã | oui | yes |
| aadani | petit enfant | small child |
| abadi | oncle paternel | paternal uncle |

Le script applique également une mise en forme de base : en-têtes, largeur des colonnes, retour à la ligne, filtre automatique et gel de la première ligne.

---

# 17. Structure du traitement

Le programme est organisé en trois grandes étapes.

## Étape 1 — Lecture / OCR

```text
PDF
 ↓
texte natif / Tesseract / Vision
 ↓
texte brut
```

## Étape 2 — Structuration

Le texte est découpé en blocs puis envoyé au LLM Groq.

Le LLM transforme les entrées en JSON avec exactement :

```json
{
  "gouran": "...",
  "french": "...",
  "english": "..."
}
```

## Étape 3 — Export

Les résultats JSON sont transformés en lignes Excel :

```text
Gouran | French | English
```

---

# 18. Gestion de plusieurs clés Groq

Le programme peut utiliser plusieurs clés.

Par exemple :

```env
GROQ_API_KEY_1=gsk_xxxxxxxxx
GROQ_API_KEY_2=gsk_yyyyyyyyy
GROQ_API_KEY_3=gsk_zzzzzzzzz
```

Si une erreur de quota, de rate limit ou une erreur réseau survient, le programme peut basculer vers la clé suivante.

Exemple :

```text
[clé Groq] bascule sur la clé n°2/3
```

Le mécanisme est prévu dans `GroqPool`.

---

# 19. Commandes principales — résumé

### Mode automatique

```bash
python Extractor/gouran_extract.py mon.pdf
```

### Texte natif

```bash
python Extractor/gouran_extract.py mon.pdf --mode native
```

### Tesseract OCR

```bash
python Extractor/gouran_extract.py mon.pdf --mode ocr
```

### Vision Groq

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision
```

### Vision + sauvegarde du texte OCR

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --save-text
```

### Vision + dossier de sortie personnalisé

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --out ./resultats
```

### Vision + nombre de colonnes personnalisé

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --columns 2
```

---

# 20. Exemple complet de première utilisation

Depuis la racine du projet :

```bash
python -m venv .venv
```

Activation Windows :

```bash
.venv\Scripts\activate
```

Installation :

```bash
pip install pymupdf pillow pytesseract groq openpyxl python-dotenv
```

Créer `.env` :

```env
GROQ_API_KEY_1=gsk_xxxxxxxxxxxxxxxxx
GROQ_API_KEY_2=gsk_xxxxxxxxxxxxxxxxx
```

Puis lancer :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --save-text
```

Résultat :

```text
Extractor/
└── excel_file/
    ├── mon.xlsx
    └── mon_ocr.txt
```

---

# 21. Vérification rapide en cas de problème

Si le programme indique qu'aucune clé Groq n'est trouvée :

```text
[ERREUR] Définis GROQ_API_KEY_1 ...
```

vérifie que `.env` contient bien :

```env
GROQ_API_KEY_1=gsk_...
```

et que l'environnement Python contient :

```bash
pip install python-dotenv groq
```

Si tu utilises Tesseract et qu'il n'est pas trouvé :

```bash
tesseract --version
```

Si cette commande échoue, Tesseract doit être installé ou ajouté au `PATH`.

Si le PDF contient plus de deux pages, le programme s'arrête car la configuration actuelle limite le traitement à :

```text
MAX_PAGES = 2
```

---

# 22. Recommandation

Pour un dictionnaire Gouran numérisé ou scanné, le mode à tester en priorité est :

```bash
python Extractor/gouran_extract.py mon.pdf --mode vision --save-text
```

Il permet d'utiliser le modèle Vision Groq pour lire les colonnes du dictionnaire, puis un LLM Groq pour structurer les entrées en trois colonnes :

```text
Gouran | French | English
```


une autre methode de lancement donc consiste donc a  lancer notre scripts en utilisant donc :

Lancement
bash
python gouran_extract.py exemplaire/dict_Gouran-French_003.pdf --mode vision --save-text


ou soit :python gouran_extract.py exemplaire/dict_Gouran-French_003.pdf --mode vision