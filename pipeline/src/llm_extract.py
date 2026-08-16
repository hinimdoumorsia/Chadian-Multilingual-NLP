"""
src/llm_extract.py
-------------------
Extraction structurée via LLM (Groq) à partir de texte brut.
Le LLM lit le texte mal formaté et le restructure en entrées propres.

Colonnes extraites (2 SEULEMENT) :
- francais       : le mot ou l'expression en français
- arabe_tchadien : la traduction en arabe tchadien (écriture arabe OU
                    transcription latine), variantes fusionnées

⚠️ Pas de transcription séparée, pas d'arabe littéraire, pas de catégorie :
   uniquement francais / arabe_tchadien, comme demandé.
"""

import json
import re
import time
from openai import OpenAI


class ProviderPool:
    """Pool round-robin de providers Groq"""

    def __init__(self, providers_cfg, settings=None):
        self.providers = []
        for p in providers_cfg:
            if not p.get("enabled", True):
                continue
            client = OpenAI(
                base_url=p["base_url"],
                api_key=p.get("api_key", "none")
            )
            self.providers.append({
                "name": p["name"],
                "client": client,
                "model": p["model"],
                "last_call": 0.0,
            })
        if not self.providers:
            raise RuntimeError("Aucun provider activé.")
        self.idx = 0
        self.max_retries = settings.get("max_retries_per_provider", 2) if settings else 2
        self.timeout = settings.get("timeout_seconds", 60) if settings else 60
        self.min_interval = 60.0 / max(settings.get("requests_per_minute_per_key", 30) if settings else 30, 1)

    def _next(self):
        p = self.providers[self.idx % len(self.providers)]
        self.idx += 1
        return p

    def raw_complete(self, system_prompt, user_prompt, max_tokens=1500):
        """Appel LLM pour la structuration"""
        last_err = None
        for _ in range(len(self.providers) * self.max_retries):
            p = self._next()
            wait = self.min_interval - (time.time() - p["last_call"])
            if wait > 0:
                time.sleep(wait)
            try:
                resp = p["client"].chat.completions.create(
                    model=p["model"],
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.0,
                    max_tokens=max_tokens,
                    timeout=self.timeout,
                )
                p["last_call"] = time.time()
                return resp.choices[0].message.content, p["name"]
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"Tous les providers ont échoué: {last_err}")


SYSTEM_PROMPT = """Tu es un expert en structuration de données lexicographiques.
On te donne un extrait BRUT d'un dictionnaire bilingue français / arabe tchadien.
Le texte est mal formaté : listes à puces, tableaux convertis en lignes
"cellule : cellule", séparateurs ";" ou "/", notes entre parenthèses, variantes.

Ta tâche : extraire CHAQUE entrée lexicale du texte et renvoyer UNIQUEMENT
un tableau JSON. Rien d'autre : pas de texte avant/après, pas de balises
markdown.

Chaque objet doit avoir EXACTEMENT 2 clés :
- "francais"       : le mot ou l'expression en français
- "arabe_tchadien" : la traduction en arabe tchadien (écriture arabe ou
                      transcription latine), telle qu'elle apparaît dans
                      le texte

Règles :
- Si plusieurs variantes/synonymes de traduction sont donnés (séparés par
  ";" ou "/"), regroupe-les dans "arabe_tchadien" séparés par " / "
- Les notes entre parenthèses qui sont de simples commentaires ou
  validations (ex: "(arabe tchadien)", "(à vérifier)", "(ça va)") ne font
  PAS partie de la traduction : ignore-les
- Si une parenthèse contient au contraire un VRAI mot différent (une
  vraie variante de traduction), garde-la comme variante dans
  "arabe_tchadien"
- Ignore les titres de section, en-têtes alphabétiques, lignes de
  séparation, numéros de page
- Si le même mot français apparaît plusieurs fois dans le texte, fusionne
  les variantes de traduction en une seule entrée
- Ne fabrique jamais une entrée qui n'existe pas dans le texte
- Le texte peut aussi contenir un tableau reformaté en lignes
  "colonne1 : colonne2" — traite-le de la même façon qu'une liste à puces

Exemple d'entrée brute :
* Feu : naar(arabe tchadien ca v)
* Fièvre : wirde(arabe tchadien)
* Fourmi : darr ; anguuraasa ; nimle

Exemple de sortie attendue :
[
  {"francais": "Feu", "arabe_tchadien": "naar"},
  {"francais": "Fièvre", "arabe_tchadien": "wirde"},
  {"francais": "Fourmi", "arabe_tchadien": "darr / anguuraasa / nimle"}
]
"""


def chunk_text(raw_text, max_chars=2200):
    """Découpe le texte en morceaux"""
    lines = raw_text.splitlines()
    chunks = []
    current = []
    current_len = 0

    for line in lines:
        line_len = len(line) + 1
        if current_len + line_len > max_chars and current:
            chunks.append("\n".join(current))
            current = []
            current_len = 0
        current.append(line)
        current_len += line_len

    if current:
        chunks.append("\n".join(current))

    return [c for c in chunks if c.strip()]


def _parse_json_array(text):
    """Parse le JSON de la réponse LLM"""
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    text = text.strip()

    try:
        return json.loads(text)
    except Exception:
        pass

    text2 = text.replace("'", '"')
    try:
        return json.loads(text2)
    except json.JSONDecodeError:
        pass

    start = text.find('[')
    end = text.rfind(']')
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except Exception:
            pass

    raise ValueError("Impossible de parser la réponse JSON")


def extract_entries_via_llm(raw_text, pool, max_chars_per_chunk=2200,
                             max_chunks=None, progress_cb=None):
    """
    Extrait les entrées lexicales (français / arabe tchadien) via LLM.

    Args:
        raw_text: Texte brut complet
        pool: ProviderPool déjà construit
        max_chunks: Nombre max de chunks (pour test)
        progress_cb: Callback de progression(i, total, n_in_chunk, error)

    Returns:
        (records, stats)
        records: liste de dicts {francais, arabe_tchadien}
    """
    chunks = chunk_text(raw_text, max_chars=max_chars_per_chunk)
    if max_chunks:
        chunks = chunks[:max_chunks]

    all_records = []
    n_chunk_errors = 0

    for i, chunk in enumerate(chunks, start=1):
        user_prompt = f"Voici le texte à structurer :\n\n{chunk}"
        error = None
        n_in_chunk = 0

        try:
            raw_response, _ = pool.raw_complete(SYSTEM_PROMPT, user_prompt, max_tokens=3000)
            parsed = _parse_json_array(raw_response)

            if not isinstance(parsed, list):
                raise ValueError("La réponse JSON n'est pas un tableau")

            for item in parsed:
                if not isinstance(item, dict) or "francais" not in item:
                    continue

                record = {
                    'francais': str(item.get('francais', '')).strip(),
                    'arabe_tchadien': str(item.get('arabe_tchadien', '')).strip(),
                }

                if record['francais']:
                    all_records.append(record)
                    n_in_chunk += 1

        except Exception as e:
            n_chunk_errors += 1
            error = str(e)

        if progress_cb:
            progress_cb(i, len(chunks), n_in_chunk, error)

    # Déduplication : on garde, pour chaque mot français, la version la
    # plus complète (traduction la plus longue / la plus riche)
    best = {}
    for r in all_records:
        key = re.sub(r'\s*\(.*?\)\s*', '', r['francais'].lower().strip()).strip()
        if not key:
            continue

        if key not in best:
            best[key] = r
        else:
            old = best[key]
            if len(r['arabe_tchadien']) > len(old['arabe_tchadien']):
                best[key] = r

    final = sorted(best.values(), key=lambda r: r['francais'].lower())

    stats = {
        "n_chunks": len(chunks),
        "n_chunk_errors": n_chunk_errors,
        "n_entries_bruts": len(all_records),
        "n_entries_uniques": len(final),
    }

    return final, stats
