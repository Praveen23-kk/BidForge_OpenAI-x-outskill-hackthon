import fitz  # PyMuPDF
import json
import os
import sys
from typing import Dict, Any, List
from openai import OpenAI

class RFPParser:
    def __init__(self, api_key: str = None):
        """
        Initializes the RFP parser using OpenAI API.
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def extract_raw_text(self, file_path: str) -> str:
        """
        Extracts raw text from PDF using PyMuPDF. 
        Falls back to OCR if the extracted text is too sparse (e.g. scanned image PDF).
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        doc = fitz.open(file_path)
        full_text = ""
        
        try:
            for page in doc:
                full_text += page.get_text() + "\n"
        finally:
            doc.close()

        # Check if the extracted text is empty or too short (scanned PDF)
        if len(full_text.strip()) < 300:
            print("Extracted text is too sparse. Attempting OCR fallback...")
            return self._ocr_fallback(file_path)

        return full_text

    def _ocr_fallback(self, file_path: str) -> str:
        """
        OCR Fallback method using pytesseract and pdf2image.
        Ensures execution doesn't fail immediately if dependencies are missing.
        """
        try:
            import pytesseract
            from pdf2image import convert_from_path
        except ImportError:
            raise ImportError(
                "PDF seems to be scanned, but OCR dependencies (pytesseract, pdf2image) are not installed.\n"
                "To resolve, run: pip install pytesseract pdf2image\n"
                "Note: You must also install the Tesseract-OCR binary on your operating system."
            )

        print("Converting PDF pages to images for OCR...")
        try:
            pages = convert_from_path(file_path, dpi=150)
            ocr_text = ""
            for idx, page_img in enumerate(pages):
                print(f"Running OCR on page {idx+1}/{len(pages)}...")
                ocr_text += pytesseract.image_to_string(page_img) + "\n"
            return ocr_text
        except Exception as e:
            raise RuntimeError(f"OCR processing failed: {str(e)}")

    def parse_rfp(self, file_path: str) -> Dict[str, Any]:
        """
        Ingests the PDF, extracts text content, and queries OpenAI
        to return structured JSON containing key RFP metadata.
        """
        # 1. Extract raw text corpus
        raw_text = self.extract_raw_text(file_path)
        
        # 2. Slice text to avoid prompt context overload
        # We target the first 10,000 characters (typically where introductory, 
        # eligibility, deadline, and required document details sit) 
        # and the last 5,000 characters (where submission rules usually sit).
        text_length = len(raw_text)
        if text_length > 15000:
            sample_context = raw_text[:10000] + "\n...[middle content omitted]...\n" + raw_text[-5000:]
        else:
            sample_context = raw_text

        if not self.client:
            print("Warning: No OpenAI API key configured. Returning structured mock schema.")
            return self._get_mock_response()

        # 3. Construct prompt
        prompt = f"""
Analyze the following Request for Proposal (RFP) document content and extract key administrative and compliance details.
Return the extracted details as a JSON object matching the requested schema.

Extract the following:
- "title": Title of the solicitation/RFP.
- "deadline": Closing date/submission deadline.
- "eligibility": List of entity eligibility criteria (who can apply).
- "required_documents": List of required forms, attachments, resumes, or certificates.
- "compliance_rules": List of strict submission compliance rules (formatting, format caps, page limits).
- "evaluation_criteria": List of criteria used to evaluate or score proposals.

RFP Content:
---
{sample_context}
---

Return ONLY a valid JSON object matching the format:
{{
  "title": "string",
  "deadline": "string",
  "eligibility": ["string"],
  "required_documents": ["string"],
  "compliance_rules": ["string"],
  "evaluation_criteria": ["string"]
}}
"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a meticulous RFP auditor extracting metadata fields."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            raise RuntimeError(f"OpenAI parsing request failed: {str(e)}")

    def _get_mock_response(self) -> Dict[str, Any]:
        """Fallback mock structured payload."""
        return {
            "title": "Municipal Cloud Infrastructure Migration RFP",
            "deadline": "2026-07-15T17:00:00Z",
            "eligibility": [
                "Must be registered vendor with local municipality",
                "Minimum 3 years active corporation history",
                "General liability insurance exceeding $2M"
            ],
            "required_documents": [
                "Form A: Cost Proposal spreadsheet",
                "Form B: Key Personnel resumes",
                "Form C: Reference case studies (minimum 3)"
              ],
            "compliance_rules": [
                "Proposal must be submitted in PDF format",
                "Maximum page length is 45 pages (excluding resumes)",
                "Minimum font size is 11pt Arial"
            ],
            "evaluation_criteria": [
                "Technical Capability (40%)",
                "Past Performance (30%)",
                "Cost Proposal efficiency (30%)"
            ]
        }


if __name__ == "__main__":
    # Command line utility invocation
    if len(sys.argv) < 2:
        print("Usage: python rfp_parser.py <path_to_pdf>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    parser = RFPParser()
    try:
        results = parser.parse_rfp(pdf_path)
        print("\nStructured Ingestion Output:")
        print(json.dumps(results, indent=2))
    except Exception as e:
        print(f"Error processing RFP: {e}")
        sys.exit(1)
