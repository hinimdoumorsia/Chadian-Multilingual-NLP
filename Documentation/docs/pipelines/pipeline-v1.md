# Pipeline V1 — Extraction des données linguistiques

## 1. Présentation

La pipeline V1 est le premier système automatisé du projet Chadian Arabic NLP destiné à extraire des correspondances lexicales français–arabe tchadien à partir de documents numériques.

Elle utilise des modèles de langage (LLM) accessibles via une API compatible avec OpenAI, notamment l'API Groq, pour transformer le contenu extrait des documents en données structurées.

Le résultat est un fichier Excel (`.xlsx`) contenant deux colonnes :

- Français
- Traduction (arabe tchadien)

La pipeline propose deux modes d'utilisation : une exécution en ligne de commande et une interface Web.

## 2. Architecture générale

La pipeline est organisée autour des composants suivants :

| Fichier | Responsabilité |
|---|---|
| `main.py` | Point d'entrée en ligne de commande et orchestration du traitement |
| `app.py` | Serveur Web Flask et gestion des requêtes |
| `src/read_input.py` | Lecture des documents PDF et texte |
| `src/llm_extract.py` | Communication avec les fournisseurs LLM, découpage du texte et extraction |
| `src/build_xlsx.py` | Transformation des résultats en fichier Excel |
| `src/config.py` | Chargement des paramètres et des clés API depuis l'environnement |
| `templates/index.html` | Interface Web utilisateur |
| `config.example.yaml` | Exemple de configuration des fournisseurs pour le mode CLI |

## 3. Flux de traitement

Le traitement suit les principales étapes suivantes :

1. Lecture du document source.
2. Extraction du texte contenu dans le document.
3. Découpage du texte en blocs pour les appels au modèle de langage.
4. Envoi des blocs aux fournisseurs LLM.
5. Analyse des réponses JSON et récupération des correspondances lexicales.
6. Élimination de certaines entrées en double.
7. Conversion des résultats en tableau de données.
8. Génération du fichier Excel.

### 3.1 Lecture des documents

Le module `read_input.py` utilise la bibliothèque `pdfplumber` pour lire les fichiers PDF.

Il prend également en charge les fichiers texte encodés en UTF-8.

Les extensions prises en charge par le lecteur sont :

- `.pdf`
- `.txt`
- `.md`

Pour les PDF, le module tente d'extraire le texte des pages ainsi que le contenu des tableaux.

Si aucun texte n'est extrait, une erreur indique que le document pourrait être scanné et nécessiter un traitement OCR.

### 3.2 Extraction par modèle de langage

Le module `llm_extract.py` utilise le client Python `openai` avec une URL de base personnalisée pour communiquer avec les fournisseurs.

La configuration par défaut utilise le modèle `llama-3.3-70b-versatile` via l'API Groq.

Le texte est découpé en blocs d'environ 2 200 caractères avant d'être envoyé aux modèles.

Le prompt demande au modèle de retourner des objets JSON contenant deux champs :

- `francais`
- `arabe_tchadien`

Les consignes demandent notamment de préserver l'écriture arabe ou la transcription latine, de ne pas inventer de correspondances et de regrouper certaines variantes.

### 3.3 Gestion des fournisseurs

La classe `ProviderPool` gère les fournisseurs configurés.

Elle prend en charge :

- La désactivation de certains fournisseurs.
- La rotation entre les fournisseurs disponibles.
- Les tentatives de nouvelle exécution après une erreur.
- Le délai maximal d'attente.
- Une limitation de la fréquence des requêtes par clé API.

La configuration CLI utilise `config.yaml`, à créer à partir de `config.example.yaml`.

Le mode Web utilise des variables d'environnement telles que `GROQ_API_KEY_1`, `GROQ_API_KEY_2`, etc.

### 3.4 Nettoyage des résultats

Les réponses des modèles sont analysées pour récupérer les objets JSON.

Les entrées sans terme français sont écartées.

La déduplication repose sur une clé construite à partir du terme français normalisé. Lorsque plusieurs entrées ont la même clé, le système conserve celle dont la traduction arabe est la plus longue.

Les résultats sont ensuite triés par ordre alphabétique du terme français.

### 3.5 Export Excel

Le module `build_xlsx.py` utilise Pandas et OpenPyXL pour générer le fichier Excel.

Le classeur contient une feuille nommée `Dictionnaire` et deux colonnes :

- `Français`
- `Traduction (arabe tchadien)`

Une mise en forme simple est appliquée aux en-têtes et à la largeur des colonnes.

## 4. Modes d'utilisation

### 4.1 Mode ligne de commande

Le point d'entrée est `main.py`.

Commande générale :

```bash
python pipeline/main.py document.pdf resultat.xlsx --config pipeline/config.yaml
```

Pour limiter le nombre de blocs traités :

```bash
python pipeline/main.py document.pdf resultat.xlsx --config pipeline/config.yaml --max-chunks 10
```

Le mode CLI permet de choisir le document source, le fichier Excel de sortie, le fichier de configuration et éventuellement le nombre maximal de blocs.

### 4.2 Mode Web

Le serveur Web est défini dans `app.py`.

Depuis le répertoire `pipeline/` :

```bash
python app.py
```

L'application est configurée pour être accessible sur :

`http://localhost:5000`

L'utilisateur peut déposer un document, lancer l'extraction, consulter un aperçu des résultats et télécharger le fichier Excel.

## 5. Configuration

### 5.1 Configuration YAML

Le fichier `config.example.yaml` fournit un exemple de configuration des fournisseurs.

Il permet de renseigner :

- Le nom du fournisseur.
- Son état d'activation.
- L'URL de l'API.
- La clé API.
- Le modèle utilisé.
- Les paramètres de tentatives, de délai d'attente et de fréquence des requêtes.

Le fichier réel `config.yaml` doit être créé localement et ne doit pas être publié avec de véritables clés API.

### 5.2 Variables d'environnement

Le mode Web charge les clés API depuis un fichier `.env`.

Exemples de noms de variables :

```env
GROQ_API_KEY_1=votre_cle_api
GROQ_API_KEY_2=votre_deuxieme_cle
```

## 6. Interface Web

L'interface permet de :

- Sélectionner ou déposer un fichier PDF ou TXT.
- Choisir un fournisseur affiché dans la liste.
- Activer ou désactiver l'option OCR affichée.
- Lancer l'extraction.
- Visualiser le nombre d'entrées et d'erreurs.
- Consulter un aperçu des résultats.
- Télécharger le fichier Excel.

L'aperçu est limité aux 50 premières entrées retournées par le serveur.

## 7. Limites et points de vigilance

L'analyse du code source fait apparaître plusieurs limites :

- **OCR :** le lecteur PDF examiné ne contient pas de mécanisme OCR. La case OCR de l'interface ne suffit donc pas à démontrer que cette fonctionnalité est opérationnelle.
- **Sélection du fournisseur :** l'interface transmet un choix de fournisseur, mais le backend examiné ne semble pas exploiter ce paramètre.
- **Déduplication :** lorsque plusieurs traductions correspondent à une même clé française, le système conserve la traduction la plus longue au lieu de fusionner les différentes variantes.
- **PDF scannés :** sans OCR effectif, les documents contenant uniquement des images ne peuvent pas être correctement lus.
- **Formats acceptés :** le lecteur prend en charge PDF, TXT et Markdown, mais l'interface Web limite la sélection aux PDF et TXT.
- **Dépendances :** le fichier `requirements.txt` doit être vérifié, car le serveur Web importe Flask alors que cette dépendance n'apparaît pas dans le fichier examiné.
- **Sécurité :** le serveur Web est configuré avec le mode debug activé. Ce paramètre ne convient pas à un déploiement en production.

Ces observations décrivent le code analysé et ne constituent pas une validation de toutes les fonctionnalités en environnement réel.

## 8. Résultat attendu

La pipeline V1 produit un fichier Excel structuré à partir d'un document source.

Ce fichier constitue une première base de données lexicale exploitable pour la constitution et l'enrichissement des ressources linguistiques du projet Chadian Arabic NLP.
