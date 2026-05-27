import fitz  # PyMuPDF
from typing import List, Dict, Any, Tuple
import os


class PDFParserService:
    @staticmethod
    def extract_text_and_pages(file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Opens a PDF file, extracts raw text for the whole file,
        and returns a tuple of (full_text, list of page-by-page text with metadata).
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        full_text = ""
        pages_data = []

        # Open the PDF using fitz (PyMuPDF)
        doc = fitz.open(file_path)
        try:
            for page_num in range(doc.page_count):
                page = doc[page_num]
                page_text = page.get_text()
                full_text += page_text + "\n"
                pages_data.append({
                    "page_number": page_num + 1,
                    "text": page_text,
                    "dimensions": {
                        "width": page.rect.width,
                        "height": page.rect.height
                    }
                })
        finally:
            doc.close()

        return full_text, pages_data

    @staticmethod
    def get_pdf_toc(file_path: str) -> List[Dict[str, Any]]:
        """
        Attempts to read outline/Table of Contents bookmarks using PyMuPDF.
        Returns a list of structured sections.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        sections = []
        doc = fitz.open(file_path)
        try:
            toc = doc.get_toc()  # Returns list of [lvl, title, page, ...]
            for item in toc:
                sections.append({
                    "level": item[0],
                    "title": item[1],
                    "page": item[2]
                })
        except Exception:
            # If bookmark extraction fails or is unsupported, return empty list
            pass
        finally:
            doc.close()

        return sections

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 1500, chunk_overlap: int = 200) -> List[str]:
        """
        Splits raw text into overlapping semantic/token windows for vector search.
        """
        words = text.split()
        chunks = []
        
        # Approximate chunk size by word count (1500 chars is ~250-300 words)
        word_chunk_size = chunk_size // 6
        word_overlap = chunk_overlap // 6
        
        if word_chunk_size <= 0:
            word_chunk_size = 100
        if word_overlap >= word_chunk_size:
            word_overlap = word_chunk_size // 2

        i = 0
        while i < len(words):
            chunk_words = words[i:i + word_chunk_size]
            chunks.append(" ".join(chunk_words))
            i += (word_chunk_size - word_overlap)

        return chunks
