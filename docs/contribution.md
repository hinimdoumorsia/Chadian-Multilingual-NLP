# Guide de contribution

## 1. Présentation

Chadian Arabic NLP est un projet consacré à la collecte, à la préparation et au traitement automatique des ressources linguistiques tchadiennes.

Les contributions peuvent concerner le développement logiciel, le traitement des données, la documentation ou l'enrichissement des ressources linguistiques.

## 2. Domaines de contribution

Plusieurs types de contributions sont possibles.

### Développement logiciel

- Amélioration des pipelines d'extraction.
- Correction des erreurs et des dysfonctionnements.
- Amélioration des interfaces.
- Optimisation des traitements.
- Ajout de fonctionnalités et prise en charge de nouveaux formats.

### Ressources linguistiques

- Identification de nouvelles ressources documentaires.
- Numérisation de dictionnaires et de documents.
- Collecte de données linguistiques.
- Vérification et correction des entrées.
- Contribution à la normalisation orthographique.

### Documentation

- Correction des pages existantes.
- Amélioration des explications techniques.
- Ajout de guides d'installation et d'utilisation.
- Documentation des nouveaux outils et formats de données.

## 3. Environnement de développement

Les contributeurs travaillant sur les outils Python peuvent préparer leur environnement avec les commandes suivantes :

```bash
git clone <URL_DU_DEPOT>
cd Chadian-Arabic-NLP

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Les dépendances propres à chaque outil doivent également être installées selon les indications de la documentation.

## 4. Organisation du travail

Avant de modifier un composant, il est recommandé de :

1. Identifier le pipeline ou le module concerné.
2. Consulter sa documentation.
3. Comprendre les formats d'entrée et de sortie.
4. Tester les modifications sur des documents de petite taille.
5. Vérifier que les fonctionnalités existantes ne sont pas affectées.

Les modifications doivent rester ciblées et ne pas introduire de changements inutiles dans les autres composants.

## 5. Bonnes pratiques de développement

Les contributeurs sont invités à respecter les principes suivants :

- Utiliser des noms de variables et de fonctions explicites.
- Organiser le code en modules lorsque cela est pertinent.
- Éviter la duplication inutile du code.
- Documenter les fonctions et les traitements importants.
- Gérer les erreurs de manière explicite.
- Tester les changements avant de les proposer.
- Mettre à jour la documentation lorsqu'une fonctionnalité évolue.

## 6. Sécurité et confidentialité

Les clés API, mots de passe et autres informations sensibles ne doivent jamais être intégrés au code source.

Les fichiers contenant des secrets, notamment `.env` et les configurations personnelles, ne doivent pas être publiés dans le dépôt.

Les contributeurs doivent également respecter les droits associés aux dictionnaires, documents et autres ressources linguistiques utilisés.

## 7. Licence et propriété intellectuelle

Le projet est actuellement distribué sous une licence propriétaire :

**Proprietary License – All Rights Reserved**

Toute publication, copie, redistribution ou réutilisation du contenu du projet nécessite l'autorisation préalable du mainteneur, conformément aux conditions applicables.

Une contribution au projet ne confère pas automatiquement un droit de redistribution ou de publication des ressources.

## 8. Proposer une contribution

Toute personne souhaitant contribuer est invitée à prendre contact avec le mainteneur du projet afin de définir le périmètre de sa contribution et les modalités de collaboration.

Les contributions peuvent porter sur le code, les ressources linguistiques, la documentation ou les travaux de recherche associés.