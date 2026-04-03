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
from services.storage import StorageService
from worker import registry, start_s3_sentinel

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

@app.on_event("startup")
async def startup_event():
    # Start the Sentinel Poller (Backup for local simulation)
    thread = threading.Thread(target=start_s3_sentinel, daemon=True)
    thread.start()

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

class S3Webhook(BaseModel):
    bucket: str
    key: str
    source: str
    event_time: str

@app.get("/api/s3/queue")
async def get_s3_queue():
    return {"queue": registry.queue}

@app.get("/api/s3/next")
async def get_next_s3():
    if registry.queue: return registry.queue[-1]
    return {}

@app.post("/api/s3/webhook")
async def s3_webhook(webhook: S3Webhook):
    """THE MASTER WEBHOOK: Handle real-time signals from AWS Lambda."""
    storage = StorageService()
    file_id = str(uuid.uuid4())
    filename = os.path.basename(webhook.key)
    local_path = os.path.join(TEMP_DIR, f"{file_id}_{filename}")
    
    print(f"Webhook: Real-time Cloud Trigger Received -> {webhook.key} 🏢🧨")
    
    if storage.download_from_s3(webhook.key, local_path):
        extraction = ExtractionService.extract_text_from_file(local_path)
        text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
        coords = extraction["coords"] if isinstance(extraction, dict) else []
        analysis_results = RedactionService.analyze_text(text)
        pii_map = RedactionService.get_pii_map(text, analysis_results)
        
        registry.queue.append({
            "id": file_id,
            "filename": filename,
            "s3_key": webhook.key,
            "text": text,
            "pii_map": pii_map,
            "coords": coords,
            "status": "LIVE FROM CLOUD"
        })
        print(f"Webhook: {filename} processed and injected into Cloud Forge dashboard. ✨")
    return {"status": "Success"}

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
            redacted_text = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
        except:
            redacted_text = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
            with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)
    else:
        redacted_text = RedactionService.redact_text_with_tokens(req.text, req.pii_map)
        with open(redacted_path, "w", encoding="utf-8") as f: f.write(redacted_text)

    # CLOUD AUTO-SYNC: The "Sovereign Hand-off"
    # If the file originated from S3 or the user explicitly requested S3 backup
    is_cloud_file = any(item['id'] == req.file_id for item in registry.queue)
    if req.save_to_s3 or "uploads/" in str(req.file_id) or is_cloud_file: 
        storage = StorageService()
        key_name = f"redacted/redacted_{req.filename}"
        storage.upload_to_s3(redacted_path, key_name)
        print(f"Cloud Hand-off: {req.filename} secured in S3 at {key_name} 🎇🛡️⚓")

    return {"status": "Success", "download_url": f"/api/download/{redacted_filename}", "redacted_text": redacted_text, "is_document": is_doc, "cloud_synced": True}

@app.post("/api/purge")
async def purge_vault():
    clear_temp_vault()
    registry.queue = []
    return {"status": "Success"}

@app.get("/api/download/{filename}")
async def download_file(filename: str):
    file_path = os.path.join(TEMP_DIR, filename)
    if not os.path.exists(file_path): raise HTTPException(status_code=404)
    return FileResponse(file_path, filename=filename, media_type="application/octet-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
