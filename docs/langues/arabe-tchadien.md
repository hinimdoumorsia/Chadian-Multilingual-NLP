# Arabe tchadien

## Présentation

L'arabe tchadien constitue l'un des principaux axes de développement du projet **Chadian Arabic NLP**. Il s'agit de construire progressivement des ressources linguistiques numériques permettant de mieux représenter cette langue dans les technologies de traitement automatique du langage naturel (TALN).

Le travail porte notamment sur la collecte, l'extraction, la structuration et la préparation de données lexicales qui pourront servir à la recherche linguistique et au développement de solutions d'intelligence artificielle adaptées au contexte tchadien.

## Ressources linguistiques

Le projet annonce un volume indicatif d'environ **10 000 lignes** de ressources en arabe tchadien. Ce chiffre est susceptible d'évoluer au fur et à mesure de l'enrichissement et de la validation des données.

Une partie importante du travail consiste à constituer des correspondances entre les expressions françaises et leurs traductions en arabe tchadien.

Les données structurées peuvent notamment contenir :

- une expression en français ;
- sa traduction en arabe tchadien ;
- des informations de provenance et de pagination lorsque ces informations sont disponibles.

## Travaux réalisés

Deux pipelines ont été développés pour contribuer à la constitution de ces ressources.

### Pipeline V1 — Extraction assistée par intelligence artificielle

Le premier pipeline permet de traiter des documents PDF, TXT et Markdown. Il utilise un modèle de langage accessible via une API compatible avec OpenAI afin d'extraire des correspondances entre le français et l'arabe tchadien.

Les résultats sont exportés dans un fichier Excel comportant deux colonnes : `Français` et `Traduction (arabe tchadien)`.

[Consulter la documentation du Pipeline V1](../pipelines/pipeline-v1.md)

### Pipeline V2 — Structuration et consolidation

Le deuxième pipeline permet de transformer des données linguistiques déjà structurées au format JSON en fichiers Excel.

Il comprend également un outil de consolidation qui rassemble les fichiers Excel générés pour différentes pages du dictionnaire.

Le dépôt contient actuellement un fichier consolidé nommé `dictionnaire_complet.xlsx`, issu de cette chaîne de traitement.

[Consulter la documentation du Pipeline V2](../pipelines/pipeline-v2.md)

## Perspectives d'exploitation

Les ressources constituées pourront contribuer à plusieurs axes de recherche et de développement :

- traduction automatique entre l'arabe tchadien et d'autres langues ;
- constitution de corpus pour l'entraînement et l'évaluation de modèles de langage ;
- développement d'outils d'assistance linguistique ;
- recherche sur la reconnaissance et la synthèse vocale ;
- intégration de ressources linguistiques dans des applications et des API.

Ces perspectives constituent des axes de développement. Elles ne signifient pas que tous ces systèmes sont déjà disponibles.

## Enrichissement des ressources

L'amélioration de ces données nécessite un travail continu de vérification, de correction et de validation linguistique, notamment avec la participation de locuteurs natifs et de personnes disposant de compétences linguistiques.

L'objectif est de construire progressivement une ressource numérique structurée, documentée et exploitable pour les futurs travaux sur l'arabe tchadien.