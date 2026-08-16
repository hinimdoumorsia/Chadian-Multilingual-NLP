"""
app.py
------
Interface web Flask (HTML pur, pas de Streamlit) : dépose un fichier
.pdf ou .txt, le pipeline extrait les entrées via LLM et renvoie un
fichier .xlsx (Français / Traduction arabe tchadien) à télécharger.

Lancer avec :
    python3 app.py

Puis ouvrir : http://127.0.0.1:5000

Nécessite un fichier .env à la racine avec tes clés Groq
(voir .env.example).
"""

import os
import tempfile
import uuid

from flask import Flask, render_template, request, send_file, jsonify
from dotenv import load_dotenv

from src.read_input import read_input_file
from src.llm_extract import ProviderPool, extract_entries_via_llm
from src.build_xlsx import records_to_dataframe, dataframe_to_xlsx
from src.config import load_providers_from_env, load_settings

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 Mo max

OUTPUT_DIR = os.path.join(tempfile.gettempdir(), "dict_pipeline_outputs")
os.makedirs(OUTPUT_DIR, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    if "file" not in request.files or request.files["file"].filename == "":
        return jsonify({"error": "Aucun fichier reçu."}), 400

    uploaded = request.files["file"]
    ext = os.path.splitext(uploaded.filename)[1].lower()
    if ext not in (".pdf", ".txt"):
        return jsonify({"error": "Format non supporté. Utilise un .pdf ou .txt"}), 400

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        uploaded.save(tmp.name)
        tmp_path = tmp.name

    try:
        raw_text = read_input_file(tmp_path)
    except Exception as e:
        os.remove(tmp_path)
        return jsonify({"error": f"Impossible de lire le fichier : {e}"}), 400
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    try:
        providers_cfg = load_providers_from_env()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    pool = ProviderPool(providers_cfg, load_settings())

    try:
        records, stats = extract_entries_via_llm(raw_text, pool)
    except Exception as e:
        return jsonify({"error": f"Erreur lors de l'extraction : {e}"}), 500

    if not records:
        return jsonify({"error": "Aucune entrée extraite de ce fichier."}), 400

    df = records_to_dataframe(records)
    out_name = f"dictionnaire_{uuid.uuid4().hex[:8]}.xlsx"
    out_path = os.path.join(OUTPUT_DIR, out_name)
    dataframe_to_xlsx(df, out_path)

    return jsonify({
        "download_url": f"/download/{out_name}",
        "n_entries": stats["n_entries_uniques"],
        "n_chunks": stats["n_chunks"],
        "n_errors": stats["n_chunk_errors"],
        "preview": records[:50],
    })


@app.route("/download/<path:filename>")
def download(filename):
    safe_name = os.path.basename(filename)
    path = os.path.join(OUTPUT_DIR, safe_name)
    if not os.path.exists(path):
        return "Fichier introuvable ou expiré.", 404
    return send_file(path, as_attachment=True, download_name="dictionnaire.xlsx")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
