# Extracteur Gouran

## 1. Présentation

L'extracteur Gouran est un outil de traitement documentaire destiné à transformer des dictionnaires bilingues ou trilingues au format PDF en fichiers Excel structurés.

Il est conçu pour faciliter la numérisation et la constitution de ressources lexicales en Gouran (Dazaga), notamment à partir de documents dont la mise en page comporte plusieurs colonnes.

Le traitement repose sur trois étapes principales :

1. Lecture du document PDF et extraction du texte.
2. Structuration des données à l'aide d'un modèle de langage fourni par Groq.
3. Exportation des résultats dans un fichier Excel.

## 2. Architecture du traitement

### 2.1. Lecture du document PDF

Le programme utilise PyMuPDF pour ouvrir et parcourir les documents PDF.

Il accepte les documents de deux pages maximum. Pour chaque page, il peut utiliser plusieurs méthodes d'extraction :

- **Mode natif :** récupération directe du texte contenu dans le PDF.
- **OCR Tesseract :** reconnaissance optique des caractères à partir d'une image de la page.
- **OCR Vision :** utilisation d'un modèle vision accessible via Groq pour reconnaître le texte.

Le mode `auto`, utilisé par défaut, privilégie l'extraction native. Lorsque le texte récupéré est insuffisant, le programme bascule automatiquement vers Tesseract.

Le traitement prend également en compte la disposition en colonnes du dictionnaire. Le nombre de colonnes est configurable et vaut deux par défaut.

### 2.2. Structuration avec un modèle de langage

Après la lecture du document, le texte est transmis à un modèle de langage accessible par l'intermédiaire de l'API Groq.

Avant cette transmission, le texte est découpé en blocs d'environ 4 500 caractères afin de faciliter son traitement.

Le modèle doit identifier les entrées lexicales et produire une structure contenant trois champs :

- `gouran` : terme en langue gouran ;
- `french` : traduction française ;
- `english` : traduction anglaise.

Le programme applique ensuite plusieurs traitements complémentaires :

- suppression de certaines phrases d'introduction parasites ;
- nettoyage des traductions ;
- suppression des doublons ;
- traitement particulier des renvois lexicographiques introduits par le mot « voir » ;
- signalement des entrées dont la traduction française est absente ou semble incorrecte.

Le script utilise également un mécanisme de nouvelle tentative en cas d'erreur temporaire, notamment lors des problèmes de réseau ou de limitation des requêtes. Plusieurs clés API Groq peuvent être configurées pour permettre leur rotation.

### 2.3. Exportation Excel

Les entrées structurées sont exportées dans un fichier Excel `.xlsx`.

Le classeur contient une feuille nommée `Dictionnaire` avec les trois colonnes suivantes :

| Gouran | French | English |
|---|---|---|
| Terme en Gouran | Traduction française | Traduction anglaise |

Le fichier bénéficie d'une mise en forme comprenant :
- des en-têtes colorés ;
- des colonnes dimensionnées ;
- le retour automatique à la ligne ;
- un gel de la première ligne ;
- des filtres sur les colonnes.

## 3. Configuration et dépendances

L'extracteur utilise notamment les bibliothèques suivantes :

- PyMuPDF : lecture et rendu des documents PDF ;
- Pillow : manipulation des images ;
- pytesseract : interface Python de Tesseract OCR ;
- Groq : communication avec les modèles de langage ;
- OpenPyXL : génération des fichiers Excel ;
- NumPy : traitement des images et séparation des colonnes ;
- python-dotenv : chargement des variables d'environnement.

Pour les modes OCR utilisant Tesseract, le moteur Tesseract doit également être installé sur le système. Les langues française (`fra`) et anglaise (`eng`) sont utilisées pour la reconnaissance.

### Clés API

Les clés API sont chargées depuis le fichier `.env`.

Les variables prises en charge sont :

- `GROQ_API_KEY`
- `GROQ_API_KEY_1`
- `GROQ_API_KEY_2`
- `GROQ_API_KEY_3`

Le modèle de structuration et le modèle vision peuvent être personnalisés à l'aide de :

- `GROQ_MODEL`
- `GROQ_VISION_MODEL`

Les clés API ne doivent jamais être intégrées directement dans le code ou publiées dans la documentation.

## 4. Utilisation

Depuis la racine du projet, l'extracteur peut être lancé avec :

```bash
python Extractor/gouran_extract.py chemin/vers/document.pdf
```

Le mode automatique est utilisé par défaut.

### Options disponibles

| Option | Description |
|---|---|
| `--mode auto` | Extraction native avec bascule vers Tesseract si nécessaire |
| `--mode native` | Extraction du texte natif du PDF |
| `--mode ocr` | OCR Tesseract forcé |
| `--mode vision` | OCR avec un modèle vision Groq |
| `--columns N` | Nombre de colonnes du document, deux par défaut |
| `--out DOSSIER` | Dossier de destination des fichiers générés |
| `--save-text` | Sauvegarde également le texte extrait dans un fichier `.txt` |

Exemples :

```bash
# Extraction automatique
python Extractor/gouran_extract.py document.pdf

# OCR Tesseract forcé
python Extractor/gouran_extract.py document.pdf --mode ocr

# OCR avec un modèle vision
python Extractor/gouran_extract.py document.pdf --mode vision

# Sauvegarde du texte extrait
python Extractor/gouran_extract.py document.pdf --save-text

# Définition d'un dossier de sortie
python Extractor/gouran_extract.py document.pdf --out resultats/
```

## 5. Organisation des résultats

Par défaut, les fichiers Excel sont enregistrés dans le dossier `Extractor/excel_file/`.

Le nom du fichier généré reprend celui du document PDF d'origine.

L'option `--save-text` permet également de conserver le texte extrait pour faciliter la vérification des résultats et le diagnostic des erreurs.

## 6. Limites et précautions

L'extracteur constitue un outil d'assistance à la constitution de ressources lexicales. Les résultats produits par OCR et par modèle de langage peuvent comporter des erreurs.

Une vérification humaine reste donc nécessaire, notamment pour :
- les caractères spécifiques du Gouran ;
- les termes dont la graphie est peu lisible ;
- les traductions ambiguës ;
- les renvois entre entrées du dictionnaire ;
- les documents dont la mise en page est complexe.

La limite actuelle de deux pages par document doit également être prise en compte lors de la préparation des fichiers PDF.

## 7. Fichier source

Le programme principal de cet extracteur est :

`Extractor/gouran_extract.py`

Il regroupe les fonctions de lecture PDF, de reconnaissance de texte, de structuration par LLM, de nettoyage et d'exportation Excel.