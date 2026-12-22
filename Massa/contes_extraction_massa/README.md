# contes_extraction_massa

Application **locale** d'extraction de corpus aligné bilingue **massa / français** (PDF à deux colonnes : massa à gauche, français à droite).

Les modèles ne tournent **pas** sur la machine locale. Deux fournisseurs sont possibles, au choix via `PROVIDER` dans `.env` :

- **`groq`** (recommandé) : Vision et LLM appelés via l'API Groq, avec rotation automatique de plusieurs clés.
- **`kaggle`** : modèles hébergés dans un notebook Kaggle (2 × T4) et appelés par API (tunnel Cloudflare).

```
 Machine locale                                   Fournisseur de modèles
┌──────────────────────────┐                     ┌─────────────────────────────┐
│ PDF ─► images (PyMuPDF)  │ ── image ─────────► │ Vision (Groq ou PaddleOCR-VL)│
│        texte brut ◄──────│ ◄── texte ───────── │                             │
│ prompt + texte ──────────│ ── chat ──────────► │ LLM (Groq ou Qwen3-8B)      │
│ JSON ◄───────────────────│ ◄── réponse ─────── │                             │
│ lignes massa|francais|   │                     └─────────────────────────────┘
│ pagesource|validation    │
│ ─► Excel (.xlsx) / CSV   │
└──────────────────────────┘
```

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env      # puis renseigner la configuration ci-dessous
```

### Configuration `.env` avec Groq

```dotenv
PROVIDER=groq
# 1 à 3 clés séparées par des virgules, sans espaces
GROQ_API_KEYS=gsk_cle1,gsk_cle2,gsk_cle3
GROQ_VISION_MODEL=qwen/qwen3.8-27b
GROQ_LLM_MODEL=qwen/qwen3.8-27b
# GROQ_REASONING_EFFORT=     (facultatif, laisser vide en cas d'erreur 400)

VISION_BACKEND=remote_http
LLM_BACKEND=openai_compatible
VISION_TASK=table
PDF_DPI=200
```

Ne jamais publier le fichier `.env` (clés API). Les identifiants de modèles Groq évoluent : vérifier la liste actuelle dans la documentation Groq si une erreur 400 ou 404 apparaît.

**Rotation des clés** : la première clé est utilisée jusqu'à ce qu'elle soit invalide (401/403, écartée définitivement) ou limitée (429, mise en pause selon `retry-after`). Le programme passe alors à la clé suivante. Si toutes sont limitées plus de `GROQ_MAX_WAIT` secondes (90 par défaut), une erreur claire est affichée.

### Configuration avec Kaggle (optionnel)

```dotenv
PROVIDER=kaggle
KAGGLE_API_URL=https://xxxx.trycloudflare.com
KAGGLE_API_KEY=la-meme-cle-que-API_KEY-du-notebook
LLM_MODEL_ID=Qwen/Qwen3-8B
```

1. Lancer le notebook Kaggle `kaggle_model_server.ipynb` (GPU T4 x2, Internet ON) jusqu'à la dernière cellule (boucle infinie).
2. Copier l'URL affichée dans `.env`. Elle change à chaque lancement du notebook.
3. Après un redémarrage, arrêter complètement la session avant de relancer (sinon erreur « address already in use » sur le port 8000).

## Utilisation

Ligne de commande (sortie Excel par défaut) :

```bash
python cli.py "contes_Masa_GOULARD_1.pdf" --pages 10 --raw --out outputs\page10.xlsx
```



Options :

| option | rôle |
|---|---|
| `--pages` | pages à traiter, ex. `1-5` ou `1-3,7` |
| `--out` | fichier de sortie `.xlsx` (défaut) ou `.csv` |
| `--raw` | enregistre aussi le texte brut de Vision dans `outputs/raw_vision.txt` |
| `--page-offset` | décalage ajouté aux numéros de page |
| `--page-number` | numéro de page pour une image seule |
| `--task` | `ocr` ou `table` |

À savoir :

- Chaque exécution **écrase** le fichier de sortie : utiliser un nom différent par lot (`outputs\lot_01.xlsx`, `outputs\lot_02.xlsx`...).
- `outputs/raw_vision.txt` est écrasé à chaque exécution avec `--raw` : le copier sous un autre nom pour le conserver.
- Les dossiers `outputs` sont créés dans le dossier courant.
- Une page en erreur est signalée à la fin (`erreurs: [...]`) sans arrêter les autres pages.

API locale :

```bash
python run.py                 # http://localhost:8080/docs
curl -X POST http://localhost:8080/extract/csv -F "file=@corpus.pdf" -F "pages=1-5" -o corpus_massa.csv
```

## Structure

```
contes_extraction_massa/
├── README.md
├── requirements.txt
├── .env.example
├── app_config.py          # configuration (.env) + rotation des clés Groq (groq_post, groq_health)
├── run.py                 # lance l'API locale
├── cli.py                 # extraction en ligne de commande
├── vision_model/          # clients vision (interface + registre)
│   ├── base.py
│   ├── remote_http.py     # Kaggle (/vision/ocr) ou Groq selon PROVIDER
│   └── __init__.py        # build_vision_model()
├── llm/                   # clients LLM (interface + registre)
│   ├── base.py
│   ├── openai_compat.py   # Kaggle (/v1/chat/completions) ou Groq selon PROVIDER
│   └── __init__.py        # build_llm()
├── prompt/
│   ├── system_prompt.txt
│   └── user_template.txt
└── api/
    ├── schemas.py
    ├── pipeline.py        # PDF -> vision -> LLM -> lignes -> Excel
    ├── main.py            # FastAPI locale
    └── __init__.py
```

## Colonnes de sortie

| colonne | contenu |
|---|---|
| massa | colonne gauche |
| francais | colonne droite |
| pagesource | numéro de page du PDF (+ `page_offset`), vide pour une image sans `page_number` |
| validation | toujours vide (relecture humaine) |

`pagesource` et `validation` sont remplies par le code, pas par le LLM.

## Changer de modèle (scalable)

- **Groq** : modifier `GROQ_VISION_MODEL` / `GROQ_LLM_MODEL` dans `.env`.
- **Kaggle** : modifier `VISION_MODEL_ID` / `LLM_MODEL_ID` dans la cellule de configuration du notebook, et le même `LLM_MODEL_ID` dans `.env`.
- **Autre fournisseur** (vLLM, Ollama, API distante) : `PROVIDER=kaggle` avec `LLM_API_URL` / `VISION_API_URL` pointant vers lui.
- **Nouveau type d'API** : ajouter un fichier dans `vision_model/` ou `llm/`, décorer la classe avec `@register_vision("nom")` ou `@register_llm("nom")`, l'importer dans le `__init__.py`, puis régler `VISION_BACKEND` / `LLM_BACKEND`.

## Endpoints de l'API locale

| méthode | route | rôle |
|---|---|---|
| GET | /health | état du fournisseur (avec Groq : une clé est acceptée, ce qui ne prouve pas que l'inférence fonctionne) |
| GET | /info | configuration active |
| POST | /extract | PDF/image -> JSON |
| POST | /extract/csv | PDF/image -> CSV |
| POST | /ocr | debug : vision seule |
| POST | /structure | debug : LLM seul |

Champs de `/extract` : `file`, `pages` (ex. `1-3,5`), `page_offset`, `page_number`, `task` (`ocr`/`table`), `include_raw`.

## Dépannage

- **Groq `401/403`** : clé invalide ou révoquée ; le programme passe à la suivante. Si toutes sont invalides, vérifier `GROQ_API_KEYS`.
- **Groq `429`** : limite atteinte ; le programme change de clé ou attend. Relancer le même lot plus tard si toutes sont limitées.
- **Groq `400`** : vérifier l'identifiant du modèle et laisser `GROQ_REASONING_EFFORT` vide.
- **Kaggle `524`** : Cloudflare coupe la requête si le serveur ne répond pas en environ 125 s. Augmenter `VISION_TIMEOUT` ne change rien : il faut réduire la durée d'inférence (voir les lignes « Vision début / fin » du notebook).
- **Kaggle `530` ou santé à `false`** : le notebook est arrêté ou l'URL a changé.
- **Mauvais alignement ou peu de lignes** : lancer avec `--raw` et lire `outputs/raw_vision.txt` pour voir ce que Vision a lu ; essayer `--task ocr`.
- **Sortie JSON invalide** : le pipeline réessaie une fois, puis signale l'erreur de la page.

## Limites connues

- Les caractères spéciaux du massa (`ŋ`, `ɗ`, `ʼ`...) peuvent être mal lus par Vision : la colonne `validation` est prévue pour la relecture humaine.
- Les résultats dépendent du modèle hébergé : noter le modèle, les prompts et la date pour toute évaluation.
- Le corpus produit est une extraction automatique, **non validé** tant qu'il n'a pas été relu.