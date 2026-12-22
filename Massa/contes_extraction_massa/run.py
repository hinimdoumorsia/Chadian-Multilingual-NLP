"""Lance l'API locale : python run.py  (puis http://localhost:8080/docs)"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8080, reload=False)
