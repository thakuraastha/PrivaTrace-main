import os
import shutil
from PIL import Image
from markitdown import MarkItDown
from pdf2image import convert_from_path
import pytesseract

class ExtractionService:
    @staticmethod
    def extract_text_from_file(file_path: str) -> str:
        """
        Extract text based on file type. Fallback to OCR for images/scanned PDFs.
        """
        ext = os.path.splitext(file_path)[1].lower()
        md = MarkItDown()
        
        try:
            # Handle standard text/docs
            result = md.convert(file_path)
            content = result.text_content.strip()
            
            # If markitdown didn't find text, it's likely a scanned document
            if not content:
                if ext == ".pdf":
                    return ExtractionService.ocr_pdf(file_path)
                elif ext in [".jpg", ".jpeg", ".png"]:
                    return ExtractionService.ocr_image(file_path)
            
            return content
        except Exception as e:
            # Fallback to OCR directly
            if ext == ".pdf":
                return ExtractionService.ocr_pdf(file_path)
            elif ext in [".jpg", ".jpeg", ".png"]:
                return ExtractionService.ocr_image(file_path)
            return f"Error extracting text: {str(e)}"

    @staticmethod
    def ocr_pdf(file_path: str) -> dict:
        """
        Convert PDF pages to images and run high-quality OCR with coordinates.
        Returns text and word-level coordinates.
        """
        try:
            pages = convert_from_path(file_path)
            full_text = ""
            all_coords = [] # List of dicts: {text, left, top, width, height, page}
            
            for i, page in enumerate(pages):
                full_text += f"--- Page {i+1} ---\n"
                # Use DICT output for easier parsing
                data = pytesseract.image_to_data(page, output_type=pytesseract.Output.DICT)
                
                for j in range(len(data['text'])):
                    word = data['text'][j]
                    if word.strip():
                        all_coords.append({
                            "text": word,
                            "left": data['left'][j],
                            "top": data['top'][j],
                            "width": data['width'][j],
                            "height": data['height'][j],
                            "page": i
                        })
                
                full_text += pytesseract.image_to_string(page) + "\n"
                
            return {"text": full_text, "coords": all_coords}
        except Exception as e:
            return {"text": f"OCR PDF Error: {str(e)}", "coords": []}
