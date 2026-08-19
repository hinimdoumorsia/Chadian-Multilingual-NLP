"""
Interface web : Coller du JSON brut → Télécharger Excel UNIQUEMENT
Sauvegarde dans output/ avec nom page_X_Y.xlsx
"""
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
import json
from pathlib import Path
import pandas as pd

app = FastAPI(title="JSON → Excel")

# =============================================================
# HTML
# =============================================================
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>JSON → Excel</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 900px; margin: 30px auto; padding: 20px; background: #f5f5f5; }
        .container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #333; }
        textarea { width: 100%; height: 400px; font-family: monospace; font-size: 14px; padding: 10px; border: 2px solid #ddd; border-radius: 5px; }
        textarea:focus { outline: none; border-color: #007bff; }
        button { background: #007bff; color: white; padding: 12px 30px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
        button:hover { background: #0056b3; }
        .download-btn { background: #28a745; color: white; padding: 12px 30px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; text-decoration: none; display: inline-block; margin: 5px; }
        .download-btn:hover { background: #1e7e34; }
        #result { margin-top: 20px; display: none; }
        .info { background: #e8f4fd; padding: 10px; border-radius: 5px; margin: 10px 0; }
        .error { background: #fde8e8; padding: 10px; border-radius: 5px; margin: 10px 0; color: #c00; }
        .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
        pre { margin:5px 0;background:#f0f0f0;padding:10px;border-radius:5px;font-size:12px;overflow:auto; }
    </style>
</head>
<body>
<div class="container">
    <h1>📖 JSON Brut → Excel</h1>
    <p>Colle ton JSON et télécharge le fichier Excel directement.</p>
    
    <form id="json-form">
        <div class="info">
            <strong>Format attendu :</strong>
            <pre>{
  "entries": [
    {"francais": "avoir honte", "arabe_tchadien": "aab", "source": "SIL_Tchad", "page": 1},
    {"francais": "refuser", "arabe_tchadien": "aba", "source": "SIL_Tchad", "page": 1}
  ]
}</pre>
        </div>
        
        <textarea id="json-input" placeholder="Colle ton JSON ici...">{
  "entries": [
    {"francais": "avoir honte", "arabe_tchadien": "aab", "source": "SIL_Tchad", "page": 1},
    {"francais": "avoir honte", "arabe_tchadien": "yiʼiib", "source": "SIL_Tchad", "page": 1},
    {"francais": "refuser", "arabe_tchadien": "aba", "source": "SIL_Tchad", "page": 1},
    {"francais": "refuser", "arabe_tchadien": "yaaba", "source": "SIL_Tchad", "page": 1},
    {"francais": "refuser", "arabe_tchadien": "aaba", "source": "SIL_Tchad", "page": 1}
  ]
}</textarea>
        
        <div style="margin-top:15px;">
            <button type="submit">🚀 Générer Excel</button>
        </div>
    </form>
    
    <div id="result">
        <div class="info" id="result-info"></div>
        <div class="row">
            <a id="download-xlsx" class="download-btn" download>⬇️ Télécharger Excel</a>
        </div>
        <div id="preview" style="margin-top:15px;max-height:300px;overflow:auto;border:1px solid #ddd;border-radius:5px;padding:10px;font-size:13px;"></div>
    </div>
    
    <div id="error" class="error" style="display:none;"></div>
</div>

<script>
document.getElementById('json-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const jsonInput = document.getElementById('json-input').value;
    const resultDiv = document.getElementById('result');
    const errorDiv = document.getElementById('error');
    const resultInfo = document.getElementById('result-info');
    const preview = document.getElementById('preview');
    
    resultDiv.style.display = 'none';
    errorDiv.style.display = 'none';
    
    try {
        const data = JSON.parse(jsonInput);
        const entries = data.entries || [];
        
        if (entries.length === 0) {
            errorDiv.textContent = '❌ Aucune entrée trouvée dans le JSON.';
            errorDiv.style.display = 'block';
            return;
        }
        
        resultInfo.textContent = `✅ ${entries.length} entrées trouvées`;
        
        let previewHtml = '<table style="width:100%;border-collapse:collapse;font-size:12px;">';
        previewHtml += '<tr style="background:#f0f0f0;"><th style="border:1px solid #ddd;padding:5px;text-align:left;">français</th><th style="border:1px solid #ddd;padding:5px;text-align:left;">arabe_tchadien</th><th style="border:1px solid #ddd;padding:5px;text-align:left;">source</th><th style="border:1px solid #ddd;padding:5px;text-align:left;">page</th></tr>';
        const show = entries.slice(0, 20);
        for (const entry of show) {
            previewHtml += `<tr><td style="border:1px solid #ddd;padding:5px;">${entry.francais || ''}</td><td style="border:1px solid #ddd;padding:5px;">${entry.arabe_tchadien || ''}</td><td style="border:1px solid #ddd;padding:5px;">${entry.source || 'SIL_Tchad'}</td><td style="border:1px solid #ddd;padding:5px;">${entry.page || 1}</td></tr>`;
        }
        if (entries.length > 20) {
            previewHtml += `<tr><td colspan="4" style="border:1px solid #ddd;padding:5px;text-align:center;font-style:italic;">... et ${entries.length - 20} entrées supplémentaires</td></tr>`;
        }
        previewHtml += '</table>';
        preview.innerHTML = previewHtml;
        
        const formData = new FormData();
        formData.append('json_data', jsonInput);
        
        const res = await fetch('/api/generate', { method: 'POST', body: formData });
        
        if (!res.ok) {
            const err = await res.text();
            errorDiv.textContent = `❌ Erreur: ${err}`;
            errorDiv.style.display = 'block';
            return;
        }
        
        const result = await res.json();
        
        document.getElementById('download-xlsx').href = `/api/download/${result.filename}/xlsx`;
        
        resultDiv.style.display = 'block';
        
    } catch (err) {
        errorDiv.textContent = `❌ JSON invalide: ${err.message}`;
        errorDiv.style.display = 'block';
    }
});
</script>
</body>
</html>
"""

# =============================================================
# ROUTES
# =============================================================
@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE


@app.post("/api/generate")
async def generate_excel(json_data: str = Form(...)):
    """Génère l'Excel à partir du JSON."""
    
    try:
        data = json.loads(json_data)
        entries = data.get('entries', [])
        
        if not entries:
            raise ValueError("Aucune entrée trouvée")
        
        # Détermine la plage de pages
        pages = sorted(set(entry.get('page', 1) for entry in entries))
        page_min = min(pages)
        page_max = max(pages)
        
        # Nom du fichier : page_X_Y
        filename = f"page_{page_min}_{page_max}"
        
        # Dossier output
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        
        # Crée le DataFrame
        df = pd.DataFrame(entries)
        
        # Colonnes dans le bon ordre
        df = df[['francais', 'arabe_tchadien', 'source', 'page']]
        
        # Sauvegarde en Excel
        xlsx_path = output_dir / f"{filename}.xlsx"
        df.to_excel(xlsx_path, index=False)
        
        return {"filename": filename}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/download/{filename}/xlsx")
async def download_xlsx(filename: str):
    """Télécharge l'Excel."""
    xlsx_path = Path("output") / f"{filename}.xlsx"
    if not xlsx_path.exists():
        raise HTTPException(status_code=404, detail="Fichier introuvable")
    return FileResponse(
        xlsx_path, 
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
        filename=f"{filename}.xlsx"
    )


# =============================================================
# LANCEMENT
# =============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)