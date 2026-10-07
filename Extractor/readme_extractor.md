# Split PDF - Decoupage Automatique de Fichiers PDF

Un script Python simple et configurable permettant de decouper un document PDF en plusieurs fichiers (par exemple, 2 pages par fichier).

---

## Description

Ce script lit un fichier PDF source, le divise par blocs de pages personnalisables, puis enregistre les fichiers generes dans un dossier de sortie specifique. Il est facile a adapter a n'importe quel projet ou document.

---

## Prerequis

- Python 3.7 ou une version ulterieure.
- La bibliotheque PyPDF2.

### Installation des dependances

Executez la commande suivante dans votre terminal ou invite de commandes pour installer la bibliotheque necessaire :

```bash
pip install PyPDF2
```

---

## Configuration et Utilisation

### 1. Preparation

Placez le fichier Python `split_pdf.py` et votre fichier PDF source dans le meme dossier (ou preparez le chemin d'acces complet vers votre fichier).

### 2. Adaptation du script

Ouvrez `split_pdf.py` dans un editeur de texte et modifiez les variables principales selon vos besoins :

```python
# 1. Chemin vers votre fichier PDF source
PDF_PATH = r"Dictionnaire-Dazaga_2023.pdf"

# 2. Dossier dans lequel les fichiers decoupes seront enregistres
OUTPUT_DIR = os.path.join(os.path.dirname(PDF_PATH), "pdf_Gouran")

# 3. Nombre de pages par fichier genere
pages_par_fichier = 2
```

Pour modifier le format de nommage des fichiers sortants, adaptez la ligne suivante dans la boucle :

```python
# Format du nom de fichier (ex: dict_Gouran-Francais_001.pdf)
nom_fichier = f"dict_Gouran-Francais_{i+1:03d}.pdf"
```

### 3. Execution

Executez le script avec la commande suivante :

```bash
python split_pdf.py
```

---

## Cas d'adaptation frequents

### Changer le nombre de pages par fichier
Si vous souhaitez decouper le document par tranche de 5 pages au lieu de 2 :
```python
pages_par_fichier = 5
```

### Utiliser un chemin absolu pour le fichier PDF
Si votre fichier ne se trouve pas dans le meme dossier que le script :
```python
PDF_PATH = r"C:\Chemin\Vers\Votre\Fichier.pdf"
```

---

## Structure des dossiers apres execution

```text
.
|-- split_pdf.py
|-- Dictionnaire-Dazaga_2023.pdf
|-- pdf_Gouran/
    |-- dict_Gouran-Francais_001.pdf
    |-- dict_Gouran-Francais_002.pdf
    |-- dict_Gouran-Francais_003.pdf
    `-- ...
```