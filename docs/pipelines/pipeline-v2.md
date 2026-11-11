# Structuration et consolidation des données linguistiques

## 1. Présentation

La pipeline V2 constitue une deuxième approche dans le traitement des ressources linguistiques du projet Chadian Arabic NLP.

Contrairement à la V1, qui utilise des modèles de langage (LLM) pour extraire des correspondances lexicales à partir de documents, la V2 intervient à partir de données linguistiques déjà structurées au format JSON.

Son objectif est de transformer ces données en fichiers Excel organisés par page, puis de regrouper ces fichiers dans un dictionnaire final.

La pipeline repose sur deux composants principaux :

- Une interface Web développée avec FastAPI, permettant de soumettre des données JSON et de générer des fichiers Excel.
- Un script Python chargé de concaténer les fichiers Excel intermédiaires.

Le résultat final est un fichier Excel contenant quatre colonnes :

- `francais`
- `arabe_tchadien`
- `source`
- `page`

## 2. Architecture générale

La V2 est organisée autour de deux scripts principaux et de répertoires de sortie.

| Composant | Responsabilité |
|---|---|
| `app.py` | Interface Web et génération des fichiers Excel à partir du JSON |
| `Concatenerpages.py` | Concaténation des fichiers Excel intermédiaires |
| `output/` | Stockage des fichiers Excel individuels et du dictionnaire final |
| `temp/` | Stockage de fichiers temporaires ou issus d'exécutions antérieures |

Le répertoire `__pycache__/`, généré automatiquement par Python, ne fait pas partie des composants fonctionnels de la pipeline.

## 3. Flux de traitement

Le fonctionnement de la V2 suit deux grandes phases :

1. Soumission des données linguistiques au format JSON.
2. Génération d'un fichier Excel pour les entrées reçues.
3. Répétition de l'opération pour les différentes pages.
4. Concaténation des fichiers Excel intermédiaires.
5. Production d'un dictionnaire Excel complet.

La V2 ne réalise pas elle-même l'extraction linguistique à partir d'un document source. Elle intervient après cette étape, lorsque les données sont déjà disponibles sous forme structurée.

### 3.1 Interface Web et réception du JSON

Le fichier `app.py` implémente une application Web avec FastAPI.

L'interface permet à l'utilisateur de coller directement un contenu JSON dans une zone de texte.

Avant l'envoi au serveur, le JavaScript intégré à la page :

- Analyse le contenu avec `JSON.parse`.
- Vérifie la présence d'un tableau `entries`.
- Vérifie que ce tableau contient au moins une entrée.
- Affiche un aperçu des 20 premières entrées.

Les données sont ensuite transmises au backend par une requête HTTP POST vers l'endpoint `/api/generate`.

### 3.2 Structure des données JSON

Le format attendu repose sur un objet contenant un tableau `entries`.

Chaque entrée représente une correspondance lexicale et peut contenir les champs suivants :

- `francais` : expression ou terme en français.
- `arabe_tchadien` : traduction en arabe tchadien.
- `source` : origine de la donnée.
- `page` : numéro de la page d'origine.

Exemple :

```json
{
  "entries": [
    {
      "francais": "avoir honte",
      "arabe_tchadien": "aab",
      "source": "SIL_Tchad",
      "page": 1
    },
    {
      "francais": "refuser",
      "arabe_tchadien": "aba",
      "source": "SIL_Tchad",
      "page": 1
    }
  ]
}
```

L'interface affiche `SIL_Tchad` et `1` comme valeurs par défaut dans l'aperçu lorsque ces informations sont absentes.

Le backend, quant à lui, construit le fichier Excel à partir des entrées reçues et impose l'ordre des quatre colonnes attendues.

### 3.3 Traitement backend et génération Excel

L'endpoint `/api/generate` reçoit les données transmises par l'interface.

Le backend effectue les opérations suivantes :

1. Récupération du contenu JSON.
2. Analyse du JSON pour accéder au tableau `entries`.
3. Vérification de la présence d'au moins une entrée.
4. Récupération des numéros de page.
5. Détermination des numéros de page minimum et maximum.
6. Construction du nom du fichier selon le format `page_X_Y.xlsx`.
7. Création du répertoire `output/` s'il n'existe pas.
8. Conversion des entrées en DataFrame avec Pandas.
9. Réorganisation des colonnes selon le schéma attendu.
10. Exportation du résultat au format Excel.

Les fichiers générés sont enregistrés dans le répertoire `output/`.

L'application expose également un endpoint GET `/api/download/{filename}/xlsx` permettant de récupérer un fichier Excel généré.

### 3.4 Concaténation des fichiers Excel

Le script `Concatenerpages.py` assure la deuxième phase du traitement.

Il recherche dans le répertoire `output/` les fichiers correspondant au motif :

```text
page_*_*.xlsx
```

Les fichiers sont triés à partir du premier numéro de page extrait de leur nom.

Pour chaque fichier :

1. Le classeur Excel est lu avec Pandas.
2. Les données sont chargées dans un DataFrame.
3. Le nombre de lignes est comptabilisé.
4. Le DataFrame est ajouté à la liste des résultats.

Les fichiers lisibles sont ensuite regroupés à l'aide de `pandas.concat()` avec `ignore_index=True`.

Le résultat est exporté dans un fichier nommé :

```text
dictionnaire_complet.xlsx
```

Ce fichier est enregistré dans le même répertoire `output/`.

Lorsqu'un fichier intermédiaire ne peut pas être lu, le script signale l'erreur et poursuit le traitement des autres fichiers.

## 4. Modes d'utilisation

### 4.1 Lancement de l'application Web

Depuis la racine du projet, lancer :

```bash
python pipeline-v2/app.py
```

L'application utilise Uvicorn et écoute sur :

```text
http://127.0.0.1:8000
```

L'utilisateur peut ensuite accéder à l'interface depuis son navigateur.

### 4.2 Génération des fichiers Excel

Dans l'interface Web :

1. Coller les données JSON dans la zone prévue.
2. Vérifier que le JSON contient un tableau `entries` valide.
3. Consulter l'aperçu des données.
4. Lancer la génération du fichier Excel.
5. Récupérer le fichier produit.

Cette opération peut être répétée pour les différentes pages du document source.

### 4.3 Génération du dictionnaire complet

Après la génération des fichiers individuels, exécuter depuis la racine du projet :

```bash
python pipeline-v2/Concatenerpages.py
```

Le dictionnaire consolidé est ensuite disponible dans :

```text
pipeline-v2/output/dictionnaire_complet.xlsx
```

## 5. Structure du dictionnaire final

Le dictionnaire consolidé contient quatre colonnes :

| Colonne | Description |
|---|---|
| `francais` | Terme ou expression en français |
| `arabe_tchadien` | Traduction en arabe tchadien |
| `source` | Origine de la donnée linguistique |
| `page` | Numéro de la page d'origine |

La conservation des informations relatives à la source et à la page permet de maintenir une référence vers le document d'origine.

## 6. Résultats obtenus

Une exécution de référence a été réalisée le 11 novembre 2026 à partir des fichiers présents dans `pipeline-v2/output/`.

Les résultats observés sont les suivants :

- 78 fichiers Excel intermédiaires détectés et traités.
- 7 320 lignes regroupées.
- Un fichier final `dictionnaire_complet.xlsx` généré avec succès.
- Quatre colonnes présentes dans le fichier final.
- Aucune valeur manquante dans les quatre colonnes.
- Aucun fichier intermédiaire illisible lors de cette exécution.

L'analyse a également identifié :

- 3 954 expressions françaises distinctes.
- 7 044 traductions tchadiennes distinctes.
- 7 183 couples français–arabe distincts.
- 4 lignes strictement dupliquées.

Ces statistiques décrivent le jeu de données analysé à cette date et peuvent évoluer lors de nouveaux traitements.

## 7. Limites et points de vigilance

L'analyse du code et de l'exécution fait apparaître plusieurs points à prendre en compte :

- **Dépendance au JSON :** la V2 ne lit pas directement les documents PDF ou les images. Elle nécessite des données déjà structurées.
- **Validation des données :** le backend vérifie la présence du tableau `entries`, mais ne réalise pas une validation approfondie de chaque champ et de son type.
- **Colonnes obligatoires :** les entrées doivent permettre de construire les quatre colonnes attendues. Une structure incomplète peut provoquer une erreur lors de la génération Excel.
- **Valeurs par défaut :** les valeurs affichées par défaut dans l'aperçu ne sont pas nécessairement ajoutées aux données transmises au backend.
- **Déduplication :** ni la génération individuelle ni la concaténation ne réalisent de déduplication. Les répétitions sont conservées.
- **Numérotation des pages :** le nom des fichiers repose sur les numéros de page présents dans les données. La concaténation trie les fichiers selon le premier numéro extrait de leur nom.
- **Fichiers illisibles :** le script de concaténation poursuit son traitement lorsqu'un fichier ne peut pas être lu. Le dictionnaire final peut donc être incomplet si certains fichiers sont ignorés.
- **Chemin de sortie :** le script utilise un chemin relatif au fichier Python pour retrouver le répertoire `output/`. Cette organisation doit être conservée.
- **Interface et backend :** la validation réalisée côté navigateur ne remplace pas une validation rigoureuse côté serveur.

Ces observations décrivent le comportement du code analysé et les résultats d'une exécution particulière. Elles ne constituent pas une validation exhaustive de tous les cas d'utilisation.

## 8. Résultat attendu

La pipeline V2 permet de transformer des données lexicales structurées au format JSON en fichiers Excel organisés par page, puis de les consolider dans un dictionnaire unique.

Elle constitue ainsi une étape de structuration et de consolidation des ressources linguistiques du projet Chadian Arabic NLP, complémentaire à la pipeline V1.