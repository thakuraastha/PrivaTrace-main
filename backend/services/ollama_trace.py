import re
import requests
import os
import redis
from typing import Dict, List, Tuple
from .redaction import RedactionService

class OllamaTraceService:
    def __init__(self, ollama_url: str = None, model: str = "smollm2"):
        self.ollama_url = ollama_url or os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.model = model
        # Connect to Redis
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.redis = redis.from_url(redis_url, decode_responses=True)

    def redact_prompt(self, user_prompt: str) -> Tuple[str, Dict[str, str]]:
        """
        Identify PII, replace with tokens, and store in Redis Cache (30 min TTL).
        """
        analysis = RedactionService.analyze_text(user_prompt)
        pii_items = RedactionService.get_pii_map(user_prompt, analysis)
        
        redacted_prompt = user_prompt
        mappings = {}
        
        for i, item in enumerate(sorted(pii_items, key=lambda x: x['start'], reverse=True)):
            token = f"<{item['entity_type']}_{i+1}>"
            original = item['text']
            
            # Store in Redis with 1800 second TTL (30 minutes)
            self.redis.setex(token, 1800, original)
            mappings[token] = original
            
            redacted_prompt = redacted_prompt[:item['start']] + token + redacted_prompt[item['end']:]
            
        return redacted_prompt, mappings

    def reidentify_text(self, ai_response: str) -> str:
        """
        Replace tokens in AI response using the Redis Cache.
        """
        final_text = ai_response
        # Find all tokens in the response like <PERSON_1>
        tokens = re.findall(r'<[A-Z_]+_\d+>', ai_response)
        
        for token in set(tokens):
            original = self.redis.get(token)
            if original:
                final_text = final_text.replace(token, original)
        return final_text

    def call_ollama(self, redacted_prompt: str) -> str:
        """
        Send the redacted prompt to the local Ollama instance.
        """
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": redacted_prompt,
                    "stream": False
                }
            )
            return response.json().get("response", "")
        except Exception as e:
            return f"Ollama Connection Error: {str(e)}"
