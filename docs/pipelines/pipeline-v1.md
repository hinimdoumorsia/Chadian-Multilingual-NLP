# Extraction de dictionnaires français / arabe tchadien

## 1. Présentation générale

Le Pipeline V1 est un outil d'extraction et de structuration de données lexicographiques. Il permet de transformer le contenu de dictionnaires bilingues français–arabe tchadien en fichiers Excel exploitables.

Son objectif est d'automatiser l'extraction des mots et expressions en français ainsi que leurs traductions en arabe tchadien, à partir de documents PDF ou de fichiers texte.

Le pipeline s'appuie sur des modèles de langage (LLM) accessibles via l'API compatible OpenAI de Groq. Ces modèles analysent le texte brut et produisent des données structurées au format JSON, ensuite converties en fichier Excel.

### Formats pris en charge

- **PDF** : extraction du texte et tentative de récupération des tableaux.
- **TXT** : lecture de fichiers texte.
- **Markdown (MD)** : lecture également prise en charge par le mode ligne de commande.

### Résultat attendu

Le fichier Excel généré contient deux colonnes :

| Colonne | Description |
|---|---|
| Français | Mot ou expression en français |
| Traduction (arabe tchadien) | Traduction correspondante en arabe tchadien |

Les traductions peuvent être conservées en écriture arabe ou en transcription latine, selon leur représentation dans le document source.

## 2. Architecture générale

Le Pipeline V1 est organisé autour de plusieurs modules Python qui assurent chacun une responsabilité précise.

```text
pipeline/
├── app.py
├── main.py
├── config.example.yaml
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── read_input.py
│   ├── llm_extract.py
│   ├── build_xlsx.py
│   └── config.py
└── templates/
    └── index.html
```

### Rôle des principaux fichiers

**`main.py` — Point d'entrée en ligne de commande**

Orchestre les différentes étapes du traitement : lecture du fichier, chargement de la configuration, extraction par LLM et génération du fichier Excel.

**`app.py` — Interface Web**

Expose le pipeline à travers une application Web développée avec Flask. Elle permet de déposer un document, de lancer son traitement et de télécharger le résultat.

**`read_input.py` — Lecture des documents**

Lit les fichiers d'entrée et retourne leur contenu sous forme de texte brut. Pour les PDF, le module extrait également les tableaux détectés et les reformate en lignes textuelles.

**`llm_extract.py` — Extraction et structuration linguistique**

Découpe le texte en blocs, interroge les fournisseurs LLM, interprète les réponses JSON et applique une déduplication des entrées.

**`build_xlsx.py` — Génération du fichier Excel**

Transforme les données extraites en DataFrame Pandas puis génère un fichier Excel avec les deux colonnes attendues.

**`config.py` — Configuration des fournisseurs**

Construit la configuration des fournisseurs Groq à partir des variables d'environnement. Ce mécanisme est utilisé par l'interface Web.

## 3. Fonctionnement détaillé

Le traitement repose sur quatre grandes étapes.

### 3.1. Lecture du document

Le module `read_input.py` identifie le format du fichier à partir de son extension.

Pour les fichiers TXT et Markdown, le contenu est directement lu en UTF-8.

Pour les PDF, le module utilise la bibliothèque `pdfplumber` :

1. Extraction du texte de chaque page.
2. Détection et récupération des tableaux.
3. Conversion des lignes de tableaux en chaînes de caractères séparées par des deux-points.
4. Regroupement du contenu dans un texte brut unique.

Cette transformation permet de présenter au modèle de langage les informations issues des tableaux sous une forme textuelle plus facilement exploitable.

**Limite :** le module ne réalise pas d'OCR. Si un PDF est constitué uniquement de pages scannées sous forme d'images et qu'aucun texte exploitable ne peut être extrait, le traitement échoue.

### 3.2. Découpage et extraction par LLM

Le module `llm_extract.py` reçoit le texte brut et le découpe en blocs successifs d'environ 2 200 caractères.

Chaque bloc est transmis à un fournisseur LLM avec des instructions précises.

Le modèle doit identifier les entrées lexicales et retourner un tableau JSON contenant exactement deux champs :

- `francais`
- `arabe_tchadien`

Les instructions demandent notamment au modèle de :

- distinguer les entrées lexicales des titres et autres éléments de mise en page ;
- ignorer les commentaires qui ne font pas partie des traductions ;
- conserver les variantes de traduction lorsqu'elles sont présentes dans une même entrée ;
- ne pas inventer de correspondances absentes du document source ;
- restructurer les informations provenant des tableaux comme celles issues des listes.

La réponse du modèle est ensuite analysée afin de récupérer les objets JSON. Plusieurs tentatives de lecture sont prévues pour gérer certaines variations de format dans les réponses.

### 3.3. Gestion des fournisseurs LLM

Le pipeline utilise une classe `ProviderPool` qui permet de gérer plusieurs fournisseurs configurés.

Les appels sont distribués selon un mécanisme de rotation (*round-robin*). Lorsqu'un appel échoue, le programme peut essayer d'autres fournisseurs, dans la limite du nombre de tentatives configuré.

Les paramètres disponibles comprennent :

- le nombre maximal de tentatives par fournisseur ;
- le délai d'attente d'une réponse ;
- la fréquence maximale d'appels par clé API.

Le mécanisme applique également un délai entre les requêtes effectuées avec une même clé afin de limiter les dépassements de fréquence autorisée.

### 3.4. Déduplication des entrées

Après l'extraction, le programme applique un traitement destiné à limiter les répétitions.

La comparaison repose sur le champ français, converti en minuscules et nettoyé des éventuelles expressions entre parenthèses.

Lorsqu'une même clé française apparaît plusieurs fois, le programme conserve l'entrée dont la traduction arabe tchadienne est la plus longue.

Les résultats sont ensuite triés par ordre alphabétique selon le champ français.

**Point important :** cette opération ne fusionne pas les traductions provenant de plusieurs occurrences. Elle conserve une seule des entrées, en privilégiant celle qui possède la traduction la plus longue.

Le programme calcule également plusieurs statistiques :

- nombre de blocs traités ;
- nombre de blocs en erreur ;
- nombre d'entrées extraites avant déduplication ;
- nombre d'entrées conservées après déduplication.

### 3.5. Génération du fichier Excel

Le module `build_xlsx.py` transforme les résultats en DataFrame Pandas.

Il renomme les deux champs techniques avec des intitulés lisibles :

- `francais` devient `Français` ;
- `arabe_tchadien` devient `Traduction (arabe tchadien)`.

Le fichier Excel est ensuite généré avec `openpyxl`.

Le classeur comporte une feuille nommée `Dictionnaire`, des en-têtes en gras et des largeurs de colonnes adaptées à la lecture.

## 4. Modes d'utilisation

Le pipeline propose deux modes d'utilisation : la ligne de commande et l'interface Web.

### 4.1. Mode ligne de commande (CLI)

Le fichier `main.py` permet d'exécuter directement le traitement depuis un terminal.

**Syntaxe générale :**

```bash
python pipeline/main.py fichier_entree.pdf fichier_sortie.xlsx --config pipeline/config.yaml
```

**Exemple avec un PDF :**

```bash
python pipeline/main.py dictionnaire.pdf dictionnaire_extrait.xlsx --config pipeline/config.yaml
```

**Exemple avec un fichier texte :**

```bash
python pipeline/main.py dictionnaire.txt dictionnaire_extrait.xlsx --config pipeline/config.yaml
```

**Limiter le traitement à deux blocs pour un test :**

```bash
python pipeline/main.py dictionnaire.pdf test.xlsx --config pipeline/config.yaml --max-chunks 2
```

L'option `--max-chunks` permet de limiter le nombre de blocs transmis aux modèles de langage. Elle est utile pour effectuer des essais sans traiter l'intégralité du document.

Le chemin de configuration est relatif au répertoire depuis lequel la commande est exécutée. Il est donc préférable de préciser explicitement `--config`.

### 4.2. Mode interface Web

Une interface Web développée avec Flask permet d'utiliser le pipeline sans passer directement par les commandes du terminal.

Depuis la racine du projet :

```bash
python pipeline/app.py
```

L'application est accessible à l'adresse :

```text
http://127.0.0.1:5000
```

Le traitement se déroule de la manière suivante :

1. Sélection ou dépôt d'un fichier PDF ou TXT.
2. Envoi du document au serveur Flask.
3. Lecture du document et extraction des données par LLM.
4. Génération du fichier Excel.
5. Affichage du nombre d'entrées extraites et des erreurs.
6. Présentation d'un aperçu des 50 premières entrées.
7. Téléchargement du fichier Excel.

L'application limite la taille des fichiers envoyés à 20 Mo.

Les fichiers générés sont enregistrés dans un répertoire temporaire du système. Le nom du fichier est généré automatiquement et le téléchargement est proposé à travers une route dédiée.

## 5. Installation et dépendances

Le pipeline utilise Python et plusieurs bibliothèques externes.

Les dépendances déclarées dans `pipeline/requirements.txt` comprennent :

| Bibliothèque | Utilisation |
|---|---|
| `pandas` | Manipulation des données tabulaires |
| `openpyxl` | Création des fichiers Excel |
| `openai` | Communication avec les API compatibles OpenAI |
| `pdfplumber` | Extraction du contenu des PDF |
| `pyyaml` | Lecture des fichiers de configuration YAML |
| `python-dotenv` | Chargement des variables d'environnement |
| `flask` | Interface Web du pipeline |

Le fichier de dépendances contient également `streamlit`, bien que l'interface Web actuellement examinée soit développée avec Flask.

### Installation

Depuis la racine du projet, après activation de l'environnement virtuel :

```bash
pip install -r pipeline/requirements.txt
```

Il est recommandé de vérifier que les dépendances sont correctement installées avant de lancer le pipeline.

## 6. Configuration des fournisseurs LLM

Le pipeline utilise deux mécanismes de configuration selon le mode d'exécution.

### 6.1. Configuration YAML pour le mode CLI

Le fichier `pipeline/config.example.yaml` constitue un modèle de configuration.

Il doit être copié sous le nom `config.yaml`, puis renseigné avec les informations des fournisseurs.

Exemple :

```yaml
providers:
  - name: groq-1
    enabled: true
    base_url: "https://api.groq.com/openai/v1"
    api_key: "VOTRE_CLE_GROQ"
    model: "llama-3.3-70b-versatile"

  - name: groq-2
    enabled: false
    base_url: "https://api.groq.com/openai/v1"
    api_key: "VOTRE_DEUXIEME_CLE_GROQ"
    model: "llama-3.3-70b-versatile"

settings:
  max_retries_per_provider: 2
  timeout_seconds: 60
  requests_per_minute_per_key: 28
```

Les principaux paramètres sont :

- `name` : nom du fournisseur ;
- `enabled` : activation ou désactivation du fournisseur ;
- `base_url` : adresse de l'API ;
- `api_key` : clé d'accès ;
- `model` : modèle de langage utilisé ;
- `max_retries_per_provider` : nombre maximal de tentatives par fournisseur ;
- `timeout_seconds` : délai maximal d'attente ;
- `requests_per_minute_per_key` : fréquence cible des requêtes par clé.

Les fournisseurs activés sont utilisés par le mécanisme de rotation.

**Sécurité :** les clés API réelles ne doivent pas être publiées dans le dépôt Git. Le fichier contenant les secrets doit être exclu du suivi Git.

### 6.2. Configuration par variables d'environnement pour Flask

L'interface Web utilise `config.py` pour construire la liste des fournisseurs à partir des variables d'environnement.

Les clés sont recherchées sous les noms suivants :

```text
GROQ_API_KEY_1
GROQ_API_KEY_2
GROQ_API_KEY_3
```

Exemple de fichier `.env` placé à la racine du projet :

```env
GROQ_API_KEY_1=votre_cle_groq_1
GROQ_API_KEY_2=votre_cle_groq_2
```

Le module `python-dotenv` permet de charger ces variables au démarrage de l'application Flask.

Le modèle utilisé par défaut est :

```text
llama-3.3-70b-versatile
```

Les paramètres de fonctionnement sont définis dans `load_settings()`.

**Différence à retenir :** le mode CLI charge directement un fichier YAML, tandis que l'interface Flask utilise les variables d'environnement. Les deux mécanismes sont distincts dans l'implémentation actuelle.

## 7. Interface Web

L'interface utilisateur est définie dans `pipeline/templates/index.html`.

Elle repose sur HTML, CSS et JavaScript, sans framework frontend spécifique.

Elle comprend les éléments suivants :

**Zone de dépôt**

Permet de sélectionner un document depuis l'ordinateur ou de le déposer directement dans la zone prévue.

**Lancement du traitement**

Le bouton de lancement envoie le fichier au serveur à travers une requête HTTP POST vers `/process`.

**Suivi et gestion des erreurs**

L'interface affiche un indicateur de traitement et présente les messages d'erreur retournés par le serveur.

**Aperçu des résultats**

Après une extraction réussie, les correspondances linguistiques sont présent