# Installation et utilisation

Cette page présente les étapes nécessaires pour préparer l'environnement de travail et utiliser les différents outils du projet Chadian Arabic NLP.

## 1. Prérequis

Avant de commencer, il faut disposer des éléments suivants :

- Python 3 installé ;
- pip pour installer les bibliothèques Python ;
- Git pour récupérer le dépôt ;
- un environnement virtuel Python ;
- une connexion Internet pour installer les dépendances et communiquer avec l'API Groq.

Certaines fonctionnalités nécessitent également Tesseract OCR.

## 2. Préparer l'environnement

Depuis le répertoire principal du projet :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Mettre pip à jour :

```bash
python -m pip install --upgrade pip
```

Installer les dépendances nécessaires à la documentation :

```bash
pip install -r requirements.txt
```

## 3. Installer les dépendances des outils

Chaque outil possède ses propres dépendances.

### 3.1. Pipeline V1

Installer les dépendances déclarées :

```bash
pip install -r pipeline/requirements.txt
```

**Remarque :** le fichier de dépendances actuel déclare Streamlit, tandis que l'interface `pipeline/app.py` utilise Flask. Il faudra harmoniser ce fichier avec les bibliothèques réellement utilisées avant de considérer l'installation comme complète.

### 3.2. Pipeline V2

Installer les dépendances nécessaires :

```bash
pip install fastapi uvicorn pandas openpyxl python-multipart
```

- FastAPI : gestion de l'application web et des routes.
- Uvicorn : serveur de lancement.
- Pandas : manipulation des données.
- OpenPyXL : génération des fichiers Excel.
- python-multipart : traitement des formulaires.

### 3.3. Extracteur Gouran

Installer les bibliothèques Python :

```bash
pip install pymupdf pillow pytesseract groq openpyxl python-dotenv
```

Pour les fonctionnalités OCR sous Ubuntu ou Debian, installer également Tesseract :

```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng
```

Tesseract est nécessaire pour les modes `ocr` et `auto` lorsque le document doit être traité par reconnaissance optique de caractères.

## 4. Configuration de l'API Groq

Les outils qui utilisent les modèles de langage nécessitent une ou plusieurs clés API Groq.

Pour le Pipeline V1 en ligne de commande, copier le fichier de configuration fourni :

```bash
cp pipeline/config.example.yaml pipeline/config.yaml
```

Modifier ensuite `pipeline/config.yaml` et remplacer les valeurs d'exemple par les clés API personnelles.

Pour l'interface web du Pipeline V1 et l'Extracteur Gouran, le projet utilise des variables d'environnement chargées depuis un fichier `.env` situé à la racine du dépôt.

Exemple de variables attendues :

```env
GROQ_API_KEY_1=votre_cle_api
GROQ_API_KEY_2=votre_deuxieme_cle_api
```

Les clés supplémentaires sont facultatives.

**Sécurité :** les fichiers `.env` et `pipeline/config.yaml` contenant des clés réelles ne doivent jamais être publiés sur un dépôt Git.

## 5. Utiliser le Pipeline V1

Le Pipeline V1 permet d'extraire des entrées linguistiques depuis des fichiers PDF ou TXT, de les structurer à l'aide d'un modèle de langage, puis de générer un fichier Excel.

Le fichier produit contient deux colonnes :

- `Français`
- `Traduction (arabe tchadien)`
### 5.1. Utilisation en ligne de commande

Le Pipeline V1 peut être exécuté depuis le répertoire principal du projet.

Pour traiter un fichier PDF :

```bash
python pipeline/main.py chemin/vers/document.pdf resultat.xlsx --config pipeline/config.yaml
```

Pour traiter un fichier texte :

```bash
python pipeline/main.py chemin/vers/document.txt resultat.xlsx --config pipeline/config.yaml
```

Le paramètre `--config` indique explicitement l'emplacement du fichier de configuration des fournisseurs LLM.

Pour limiter le traitement à deux blocs de texte lors d'un test :

```bash
python pipeline/main.py chemin/vers/document.pdf resultat.xlsx --config pipeline/config.yaml --max-chunks 2
```

Le fichier Excel généré est enregistré à l'emplacement indiqué dans la commande.

## 6. Utiliser le Pipeline V2

Le Pipeline V2 transforme des données JSON déjà préparées en fichiers Excel. Il ne réalise pas lui-même l'extraction linguistique depuis les PDF.

Depuis le répertoire principal :

```bash
cd pipeline-v2
python app.py
```

L'interface est accessible à l'adresse :

```text
http://127.0.0.1:8000
```

Après avoir généré les fichiers Excel individuels, le script de consolidation permet de les réunir dans un seul fichier :

```bash
python Concatenerpages.py
```

Le fichier consolidé est enregistré dans `pipeline-v2/output/dictionnaire_complet.xlsx`.

## 7. Utiliser l'Extracteur Gouran

L'Extracteur Gouran traite des documents PDF et produit des fichiers Excel structurés autour de trois colonnes :

- Gouran
- French
- English

Il accepte plusieurs modes de traitement :

| Mode | Description |
|---|---|
| `auto` | Essaie d'abord l'extraction native, puis utilise l'OCR si nécessaire. |
| `native` | Extrait le texte directement depuis le PDF. |
| `ocr` | Utilise Tesseract pour reconnaître le texte. |
| `vision` | Utilise un modèle de vision Groq pour traiter le document. |

Depuis le répertoire principal, exemple :

```bash
python Extractor/gouran_extract.py Extractor/exemplaire/dict_Gouran-French_003.pdf --mode vision
```

Pour conserver également le texte extrait :

```bash
python Extractor/gouran_extract.py Extractor/exemplaire/dict_Gouran-French_003.pdf --mode vision --save-text
```

Il est également possible de lancer le script depuis le répertoire `Extractor` :

```bash
cd Extractor
python gouran_extract.py exemplaire/dict_Gouran-French_003.pdf --mode vision
```

Les fichiers Excel sont enregistrés par défaut dans le répertoire de sortie prévu par le script.

## 8. Résolution des problèmes courants

### Module Python introuvable

Une erreur `ModuleNotFoundError` indique généralement qu'une dépendance n'est pas installée dans l'environnement Python actif.

Vérifier que l'environnement virtuel est activé, puis installer la bibliothèque manquante :

```bash
python -m pip install nom_du_module
```

### Clé API Groq absente

Vérifier la présence des variables `GROQ_API_KEY_1`, `GROQ_API_KEY_2`, etc., dans le fichier `.env` ou dans le fichier de configuration utilisé.

Ne jamais partager publiquement ces clés.

### Problème de reconnaissance OCR

Vérifier que Tesseract est installé et que les langues française et anglaise sont disponibles.

### Fichier Excel non généré

Vérifier que le document d'entrée existe, que le traitement s'est terminé sans erreur et que le répertoire de sortie est accessible en écriture.

---

*Les commandes et dépendances présentées correspondent à l'état actuel du dépôt. Certaines configurations devront être harmonisées à mesure que les outils évoluent.*