from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import shutil
import uuid
import re
import threading
from PIL import Image, ImageDraw
from pdf2image import convert_from_path
from services.redaction import RedactionService
from services.extract import ExtractionService
import requests
import json

app = FastAPI(title="PrivaTrace Core v4.19", version="4.19")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = "temp_vault"
os.makedirs(TEMP_DIR, exist_ok=True)

# No startup tasks required in the basic version

def clear_temp_vault():
    for f in os.listdir(TEMP_DIR):
        p = os.path.join(TEMP_DIR, f)
        try:
            if os.path.isfile(p): os.unlink(p)
            elif os.path.isdir(p): shutil.rmtree(p)
        except: pass

clear_temp_vault()

# Models
class PiiItem(BaseModel):
    text: str
    entity_type: str
    active: bool = True
    custom_alias: Optional[str] = None
    start: Optional[int] = None
    end: Optional[int] = None

class RedactRequest(BaseModel):
    file_id: Optional[str] = None
    filename: str
    text: str
    pii_map: List[PiiItem]
    language: str = "en"
    save_to_s3: bool = False
    coords: Optional[List[Dict[str, Any]]] = None

class ChatRequest(BaseModel):
    prompt: str
    model: str = "smollm2"


@app.post("/api/analyze")
async def analyze_file(file: UploadFile = File(...), language: str = Form("en")):
    file_id = str(uuid.uuid4())
    temp_path = os.path.join(TEMP_DIR, f"{file_id}_{file.filename}")
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    try:
        extraction = ExtractionService.extract_text_from_file(temp_path)
        text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
        coords = extraction["coords"] if isinstance(extraction, dict) else []
        analysis_results = RedactionService.analyze_text(text, language)
        pii_map = RedactionService.get_pii_map(text, analysis_results)
        return {"file_id": file_id, "filename": file.filename, "text": text, "pii_map": pii_map, "coords": coords}
    except Exception as e: raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/redact")
async def redact_file(req: RedactRequest):
    is_doc = req.filename.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg'))
    redacted_filename = f"redacted_{req.filename}"
    if not is_doc and not redacted_filename.endswith('.txt'): redacted_filename += ".txt"
        
    redacted_path = os.path.join(TEMP_DIR, redacted_filename)
    original_target = next((f for f in os.listdir(TEMP_DIR) if f.startswith(str(req.file_id))), req.filename)
    original_path = os.path.join(TEMP_DIR, original_target)

    # 1. VISUAL BURN
    if is_doc and os.path.exists(original_path) and req.coords:
        try:
            pages = convert_from_path(original_path)
            active_texts = [p.text.lower() for p in req.pii_map if p.active]
            redacted_pages = []
            for i, page in enumerate(pages):
                draw = ImageDraw.Draw(page)
                for cord in req.coords:
                    if cord['page'] == i and any(cord['text'].lower() in at for at in active_texts):
                        draw.rectangle([cord['left'], cord['top'], cord['left']+cord['width'], cord['top']+cord['height']], fill="black", outline="black")
                redacted_pages.append(page)
            if redacted_pages: redacted_pages[0].save(redacted_path, save_all=True, append_images=redacted_pages[1:])
            redacted_text, _ = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
        except:
            redacted_text, _ = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
            with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)
    else:
        redacted_text, _ = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
        with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)

    return {"status": "Success", "download_url": f"/api/download/{redacted_filename}", "redacted_text": redacted_text, "is_document": is_doc, "cloud_synced": False}

@app.post("/api/purge")
async def purge_vault():
    clear_temp_vault()
    pass
    return {"status": "Success"}

@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(TEMP_DIR, filename)
    if not os.path.exists(file_path): raise HTTPException(status_code=404)
    return FileResponse(file_path, filename=filename, media_type="application/octet-stream")

@app.post("/api/chat")
async def secure_chat(req: ChatRequest):
    """
    SECURE CHAT PIPELINE: Redact -> Ollama -> Re-Identify
    """
    try:
        # Step 1: Analyze & Redact the user's prompt locally
        analysis = RedactionService.analyze_text(req.prompt)
        pii_items = RedactionService.get_pii_map(req.prompt, analysis)
        redacted_prompt, pii_map = RedactionService.redact_text_with_tokens(req.prompt, pii_items)
        
        # Step 2: Forward ONLY the redacted prompt to Ollama
        ollama_url = os.getenv("OLLAMA_URL", "http://host.docker.internal:11434")
        response = requests.post(f"{ollama_url}/api/generate", json={
            "model": req.model,
            "prompt": f"Answer concisely: {redacted_prompt}",
            "stream": False
        }, timeout=45)
        
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="Ollama Node Offline")
            
        ollama_raw_response = response.json().get("response", "AI is silent...")
        
        # Step 3: Re-Identify the AI response locally (restores PII)
        final_response = RedactionService.reidentify_text(ollama_raw_response, pii_map)
        
        return {
            "original_prompt": req.prompt,
            "redacted_prompt": redacted_prompt,
            "ollama_raw_response": ollama_raw_response,
            "final_response": final_response
        }
    except Exception as e:
        print(f"Secure Chat Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
