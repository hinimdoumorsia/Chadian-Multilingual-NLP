# Architecture technique globale

## 1. Présentation générale

Le projet **Chadian Arabic NLP** est organisé autour de ressources linguistiques, d'outils de traitement et de fichiers de résultats.

Son objectif général est de faciliter la collecte, l'extraction, la préparation et la structuration de ressources linguistiques tchadiennes afin de constituer progressivement des données exploitables pour des applications de traitement automatique des langues.

L'organisation actuelle repose principalement sur trois outils :

- **Pipeline V1** : extraction et structuration de données à partir de documents textuels.
- **Pipeline V2** : transformation de données déjà structurées en fichiers Excel.
- **Extracteur Gouran** : traitement spécialisé des dictionnaires Gouran/Dazaga au format PDF.

Ces outils sont complémentaires, mais ils ne réalisent pas exactement les mêmes opérations.

## 2. Organisation du dépôt

Le dépôt est organisé en plusieurs répertoires, chacun ayant un rôle particulier.

### Ressources linguistiques

- `Gouran/` : contient notamment le dictionnaire Dazaga de 2023 et ses fichiers PDF découpés.
- `kanembou/` : contient le dictionnaire Kanembu-Français, ses versions découpées et un fichier Excel de travail.

Ces répertoires regroupent les documents servant de sources aux travaux linguistiques.

### Outils de traitement

- `pipeline/` : contient les éléments du Pipeline V1, notamment le programme principal, la configuration, les modules de traitement et les ressources de son interface.
- `pipeline-v2/` : contient l'application du Pipeline V2 ainsi qu'un outil de consolidation des fichiers Excel.
- `Extractor/` : contient le programme spécialisé dans le traitement des dictionnaires Gouran, sa documentation et ses ressources associées.

### Documentation

- `docs/` : contient les pages de documentation du projet, organisées par langue et par outil.
- `mkdocs.yml` : définit la configuration et la navigation du site documentaire.

## 3. Les différents outils de traitement

### 3.1. Pipeline V1

Le Pipeline V1 permet de partir de documents textuels pour produire des données structurées.

Il prend notamment en charge les formats PDF, TXT et Markdown. Le contenu extrait est ensuite transmis à un modèle de langage via l'API Groq afin d'identifier et de structurer les informations linguistiques.

Le résultat est exporté dans un fichier Excel organisé autour de deux champs : le français et la traduction en arabe tchadien.

### 3.2. Pipeline V2

Le Pipeline V2 suit une approche différente.

Il reçoit des données déjà structurées au format JSON, notamment à travers son interface web. Il les transforme ensuite en fichiers Excel.

Un second programme, `Concatenerpages.py`, permet de regrouper plusieurs fichiers Excel générés en un seul fichier.

Ce pipeline intervient donc principalement dans la conversion et la consolidation de données préparées en amont.

### 3.3. Extracteur Gouran

L'extracteur Gouran est un outil spécialisé dans le traitement des dictionnaires Dazaga.

Il permet de traiter des documents PDF de deux pages maximum. Selon le mode choisi, le contenu peut être récupéré directement depuis le PDF ou par reconnaissance optique de caractères (OCR).

Le contenu récupéré est ensuite transmis à un modèle de langage pour structurer les entrées du dictionnaire.

Le résultat est exporté dans un fichier Excel comportant trois champs : Gouran, français et anglais.

## 4. Circulation générale des données

Les différents outils peuvent être représentés par les parcours suivants.

**Parcours du Pipeline V1**

Document PDF, TXT ou Markdown → Extraction du texte → Structuration par IA → Export Excel.

**Parcours du Pipeline V2**

Données JSON préparées → Interface de génération → Fichiers Excel → Consolidation éventuelle.

**Parcours de l'extracteur Gouran**

Dictionnaire PDF → Extraction du texte ou OCR → Structuration par IA → Export Excel.

Ces parcours montrent que le projet dispose de plusieurs mécanismes de préparation des ressources linguistiques, adaptés à la nature des documents et des données disponibles.

## 5. Technologies utilisées

Les outils du projet s'appuient notamment sur les technologies suivantes :

- **Python** : langage principal de développement des outils de traitement.
- **Groq** : accès aux modèles de langage utilisés pour certaines opérations de structuration.
- **FastAPI** : framework utilisé pour l'interface du Pipeline V2.
- **PyMuPDF** : lecture et manipulation de documents PDF.
- **Tesseract OCR** : reconnaissance optique de caractères utilisée par l'extracteur Gouran.
- **Pandas et OpenPyXL** : manipulation et génération de fichiers Excel.
- **MkDocs Material** : génération du site de documentation.

## 6. État et évolution de l'architecture

L'organisation actuelle reflète plusieurs étapes de développement et d'expérimentation.

Les outils sont présentés séparément afin de distinguer leurs responsabilités et leurs modes de fonctionnement. Les ressources linguistiques et les fichiers générés sont également conservés dans des répertoires dédiés.

La qualité, la couverture et la validation linguistique des données produites restent des sujets distincts qui nécessitent des travaux spécifiques. La présence d'un fichier Excel ne signifie donc pas, à elle seule, que le contenu a été entièrement vérifié ou validé.

À terme, l'architecture pourra évoluer vers une organisation plus unifiée, avec des formats de données harmonisés et des mécanismes communs de validation, de suivi et de réutilisation des ressources.