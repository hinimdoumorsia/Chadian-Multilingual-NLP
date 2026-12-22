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
Pour accéder à la documentation technique complète du projet, suivez ce lien(elle est encore en cours donc vous n'y trouverai pas grande chose juste les bases) : 
[Chadian Arabic NLP Documentation](https://chadian-arabic-nlp.readthedocs.io/en/latest/)



## Fonctionnalités

- **Collecte de données linguistiques :** collecte de ressources textuelles et linguistiques issues de différentes sources.
- **Préparation et structuration des données :** nettoyage, normalisation, annotation, déduplication et constitution de datasets exploitables.
- **Pipelines d'extraction :** développement de pipelines automatisés pour extraire et transformer les données depuis différentes sources et différents formats.
- **Développement de modèles d'IA :** conception, adaptation et entraînement de modèles spécialisés dans les langues tchadiennes.
- **Benchmarking et évaluation :** comparaison des modèles existants, évaluation des performances et suivi des expérimentations.
- **Entraînement continu :** enrichissement des datasets et amélioration progressive des modèles à partir de nouvelles données.
- **Bibliothèques Python :** intégration et distribution des ressources linguistiques à travers des bibliothèques Python pour faciliter leur exploitation.
- **API et services d'inférence :** développement et mise à disposition d'API permettant d'accéder aux modèles et d'exploiter leurs capacités en temps réel.


## Contribuer au projet

Ce projet est **ouvert aux contributeurs volontaires** : amélioration du pipeline d'extraction, correction de bugs, amélioration de l'interface, ajout de nouvelles fonctionnalités (OCR pour les PDF scannés, support d'autres formats, etc.) sont les bienvenus.
## Licence

Proprietary License – All Rights Reserved

**NB:** Le contenu de ce projet ne peut être publié, copié, partagé ou redistribué sans l’autorisation préalable du mainteneur. Les contributions au projet restent autorisées.



# exemple de lancement 

python cli.py "contes_Masa_GOULARD_1.pdf" --pages 1 --raw --out outputs\test_page1.xlsx
