import os
import time
import uuid
import threading
from services.storage import StorageService
from services.redaction import RedactionService
from services.extract import ExtractionService

# Shared Cloud Registry for the 'Zero-Click' Experience
# In a production app, this would be Redis. Here, we use a thread-safe singleton.
class CloudRegistry:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(CloudRegistry, cls).__new__(cls)
                cls._instance.queue = [] # List of analyzed files
                cls._instance.processed_keys = set() # To avoid re-processing
        return cls._instance

registry = CloudRegistry()

def start_s3_sentinel():
    """
    Background worker that simulates an S3 Event Trigger (Lambda).
    """
    storage = StorageService()
    print("S3 Sentinel: Online and Watching 'uploads/' folder... 👁️🛡️")

    while True:
        try:
            # 1. Peek into the S3 'uploads' folder
            files = storage.list_s3_files(prefix="uploads/")
            
            for s3_key in files:
                if s3_key in registry.processed_keys or s3_key.endswith("/"):
                    continue
                
                print(f"S3 Sentinel: New Cloud Document Detected -> {s3_key}")
                
                # 2. AUTO-INJEST: Download to local vault
                file_id = str(uuid.uuid4())
                filename = os.path.basename(s3_key)
                local_path = os.path.join("temp_vault", f"{file_id}_{filename}")
                
                if storage.download_from_s3(s3_key, local_path):
                    # 3. AUTO-ANALYZE: Run OCR + AI Scan
                    print(f"S3 Sentinel: Auto-Analyzing {filename}... 🤖📈")
                    extraction = ExtractionService.extract_text_from_file(local_path)
                    
                    text = extraction["text"] if isinstance(extraction, dict) else str(extraction)
                    coords = extraction["coords"] if isinstance(extraction, dict) else []
                    
                    analysis_results = RedactionService.analyze_text(text)
                    pii_map = RedactionService.get_pii_map(text, analysis_results)
                    
                    # 4. REGISTRY: Add to the 'Cloud Forge' Feed
                    registry.queue.append({
                        "id": file_id,
                        "filename": filename,
                        "s3_key": s3_key,
                        "text": text,
                        "pii_map": pii_map,
                        "coords": coords,
                        "status": "Ready for Review"
                    })
                    registry.processed_keys.add(s3_key)
                    print(f"S3 Sentinel: {filename} is now LIVE in the Cloud Forge tab. ✨")

        except Exception as e:
            print(f"S3 Sentinel Error (Still running): {e}")

        time.sleep(8) # Poll every 8 seconds for the demo

if __name__ == "__main__":
    # Test run
    start_s3_sentinel()
