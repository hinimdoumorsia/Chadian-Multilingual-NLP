# Gouran (Dazaga)

## Présentation

Le projet Chadian Arabic NLP intègre une ressource lexicographique consacrée au Dazaga, désigné dans le projet comme le Gouran. Cette ressource sert de base à la constitution d'un corpus lexical structuré et exploitable dans les traitements informatiques des langues tchadiennes.

Le document de référence disponible dans le dépôt est le **Dictionnaire Dazaga**, quatrième édition, publié en 2023 par le Centre Culturel Palmeraie. Il comporte 250 pages et annonce plus de 4 500 traductions en français et en anglais.

## Source documentaire

Le fichier principal est :

`Gouran/Dictionnaire-Dazaga_2023.pdf`

Il contient notamment :

- des entrées lexicales en Dazaga ;
- leurs traductions en français et en anglais ;
- des indications grammaticales ;
- des exemples d'utilisation ;
- des renvois vers d'autres entrées ;
- des indications de prononciation et certaines variantes.

Le dictionnaire comporte également un guide consacré à l'orthographe Dazaga.

## Quelques particularités orthographiques

Selon le guide orthographique du dictionnaire, l'alphabet présenté comprend 33 lettres, dont 21 consonnes et 12 voyelles.

Certaines lettres possèdent des valeurs particulières pour un lecteur francophone. Par exemple :

- `c` se prononce comme le son « tch » ;
- `j` correspond au son « dj » ;
- `ñ` se rapproche du son « gn » ;
- `š` se prononce comme le son « ch » ;
- `ŋ` correspond approximativement au son « ng ».

Le dictionnaire distingue également des voyelles tendues (`î`, `ê`, `ô`, `û`) et des voyelles non marquées (`a`, `e`, `i`, `o`, `u`). Ces distinctions doivent être préservées lors de l'extraction et de la normalisation des données.

## Traitement dans le projet

Le projet dispose d'un extracteur spécialisé, situé dans :

`Extractor/gouran_extract.py`

Cet outil permet de traiter les documents PDF du dictionnaire et de structurer les informations lexicales à l'aide d'un modèle de langage.

Le traitement comprend notamment :

1. La lecture du document PDF.
2. L'extraction du texte ou le recours à l'OCR lorsque cela est nécessaire.
3. La structuration des entrées lexicales avec un modèle de langage.
4. Le nettoyage et l'organisation des traductions.
5. La génération d'un fichier Excel.

L'extracteur prévoit plusieurs modes de lecture : `auto`, `native`, `ocr` et `vision`.

## Données actuellement extraites

Trois fichiers Excel sont actuellement présents dans `Extractor/excel_file/` :

| Fichier | Nombre d'entrées |
|---|---:|
| `dict_Gouran-French_003.xlsx` | 36 |
| `dict_Gouran-French_004.xlsx` | 36 |
| `dict_Gouran-French_005.xlsx` | 36 |
| **Total** | **108** |

Chaque fichier contient une feuille `Dictionnaire` organisée en trois colonnes :

- `Gouran` : entrée lexicale ;
- `French` : traduction française ;
- `English` : traduction anglaise.

Ce volume correspond uniquement aux trois fichiers actuellement disponibles dans le dossier de sortie. Il ne représente pas la totalité du dictionnaire de référence.

## Perspectives

Les prochaines étapes pourront porter sur :

- l'élargissement de l'extraction à davantage de pages du dictionnaire ;
- la vérification linguistique des entrées extraites ;
- la préservation des caractères spécifiques à l'orthographe Dazaga ;
- l'amélioration de la cohérence des traductions ;
- la constitution d'un corpus lexical structuré destiné aux futurs travaux de traitement automatique du langage.

L'objectif est de transformer progressivement cette ressource documentaire en données linguistiques structurées, réutilisables pour la recherche et le développement d'outils numériques pour les langues tchadiennes.