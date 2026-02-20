import os
import uvicorn
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from server.websocket import websocket_router
from rag.ingestion import ingest_document

app = FastAPI(title="Voice Assistant API")

# Mount static files
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include WebSockets
app.include_router(websocket_router)

@app.get("/", response_class=HTMLResponse)
async def get_index():
    index_path = os.path.join(static_dir, "index.html")
    with open(index_path, "r") as f:
        return HTMLResponse(content=f.read())

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload PDF, TXT, or MD for RAG ingestion."""
    if not file.filename.endswith(('.txt', '.md')): # simplified
        return HTTPException(status_code=400, detail="Only .txt and .md supported for now.")
        
    content = await file.read()
    text = content.decode('utf-8')
    
    chunks = ingest_document(file.filename, text)
    return {"message": f"Successfully ingested {file.filename} into {chunks} chunks."}

@app.get("/health")
def health_check():
    return {"status": "ok"}
