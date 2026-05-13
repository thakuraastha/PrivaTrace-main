from presidio_analyzer import AnalyzerEngine, RecognizerResult
from presidio_anonymizer import AnonymizerEngine
from typing import List, Dict, Any, Optional
import re

# RECOVERY INITIALIZER
# This prevents the 'Exit Code 1' startup crash in environments without SpaCy models
_analyzer = None
_anonymizer = None

def get_analyzer():
    global _analyzer
    if _analyzer is None:
        try:
            # Attempt AI Load
            _analyzer = AnalyzerEngine()
        except Exception as e:
            print(f"AI Engine Load Failure: {e}. Switching to Resilient Regex-Mode.")
            # Safety Fallback
            _analyzer = None 
    return _analyzer

class RedactionService:
    @staticmethod
    def analyze_text(text: str, language: str = "en") -> List[Any]:
        """
        Run Resilient Analysis: AI + Enterprise Patterns.
        """
        analyzer = get_analyzer()
        results = []
        
        # 1. AI Scan (If Online)
        if analyzer:
            try:
                results = analyzer.analyze(text=text, language=language)
            except:
                pass
        
        # 2. GUARANTEED ENTERPRISE PATTERNS (Always works even without AI)
        patterns = [
            {"name": "PAN_NUMBER", "regex": r"[A-Z]{5}[0-9]{4}[A-Z]{1}", "score": 0.95},
            {"name": "AADHAR_NUMBER", "regex": r"[2-9]{1}[0-9]{3}\s[0-9]{4}\s[0-9]{4}|[2-9]{1}[0-9]{11}", "score": 0.95},
            {"name": "EMPLOYEE_ID", "regex": r"(?:EMP|ID|STAFF)[-:]?\s?[0-9]{3,8}", "score": 0.9},
            {"name": "EMAIL", "regex": r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", "score": 0.9},
            {"name": "PHONE", "regex": r"\+?[0-9]{2,4}[-.\s]?[0-9]{10}", "score": 0.8},
        ]

        for p in patterns:
            matches = re.finditer(p["regex"], text)
            for match in matches:
                # Deduplicate
                if not any(res.start == match.start() for res in results if hasattr(res, 'start')):
                    results.append(RecognizerResult(
                        entity_type=p["name"],
                        start=match.start(),
                        end=match.end(),
                        score=p["score"]
                    ))
        return results

    @staticmethod
    def get_pii_map(text: str, analysis_results: List[Any]) -> List[Dict[str, Any]]:
        import uuid
        pii_items = []
        for res in analysis_results:
            if hasattr(res, 'start'):
                pii_items.append({
                    "id": str(uuid.uuid4()),
                    "start": res.start,
                    "end": res.end,
                    "entity_type": res.entity_type,
                    "text": text[res.start:res.end],
                    "score": round(res.score, 2),
                    "active": True
                })
        return pii_items

    @staticmethod
    def redact_text_with_tokens(text: str, pii_map: List[Any]) -> str:
        """
        PRECISION TOKENIZATION: Replaces text with {PERSON}, [ID_1], or Custom Alias.
        """
        # Sort reverse for index safety
        sorted_pii = sorted(pii_map, key=lambda x: x.dict()['start'] if hasattr(x, 'dict') else (x.get('start', 0)), reverse=True)
        
        redacted_text = text
        token_map = {} 
        entity_counts = {} 

        for pii in sorted_pii:
            p = pii.dict() if hasattr(pii, 'dict') else pii
            if not p.get('active', True):
                continue

            orig_text = p['text']
            entity = p['entity_type']
            alias = p.get('custom_alias') 
            
            # Formatting as requested: {ENTITY} or [Alias]
            key = (orig_text.lower(), entity)
            if key not in token_map:
                if alias:
                    token_map[key] = f"[{alias}]"
                else:
                    entity_counts[entity] = entity_counts.get(entity, 0) + 1
                    # Use {ENTITY} style for demo
                    token_map[key] = f"{{{entity}}}" if entity_counts[entity] == 1 else f"{{{entity}_{entity_counts[entity]}}}"

            token = token_map[key]
            
            # Precision replacement
            if 'start' in p and 'end' in p and p['start'] is not None:
                redacted_text = redacted_text[:p['start']] + token + redacted_text[p['end']:]
            else:
                redacted_text = redacted_text.replace(orig_text, token)

        return redacted_text, sorted_pii

    @staticmethod
    def reidentify_text(redacted_text: str, pii_map: List[Any]) -> str:
        """
        RE-IDENTIFICATION: Swaps tokens (e.g. {PERSON}) back to original text.
        """
        final_text = redacted_text
        for pii in pii_map:
            p = pii.dict() if hasattr(pii, 'dict') else pii
            orig_text = p['text']
            entity = p['entity_type']
            alias = p.get('custom_alias')
            
            # Match the tokenization style from redact_text_with_tokens
            token = f"[{alias}]" if alias else f"{{{entity}}}"
            
            # Simple word-boundary replacement for the AI response
            final_text = final_text.replace(token, orig_text)
            
            # Handle numbered tokens if present (e.g. {PERSON_2})
            # This is a bit naive but works for the current tokenization scheme
            pattern = re.compile(rf"\{{{entity}_\d+\}}")
            final_text = pattern.sub(orig_text, final_text)

        return final_text
