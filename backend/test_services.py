import os
import uuid
import sys

# Ensure backend folder is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.parser_service import PDFParserService
from app.services.export_service import ExportService
from app.services.ai_service import AIService
from app.core.vector_store import add_to_vector_store, query_vector_store, delete_from_vector_store

def run_tests():
    print("==================================================")
    print("            BIDFORGE SERVICE UNIT TESTS           ")
    print("==================================================")

    # 1. Test Parser Service Chunking
    print("\n[1/4] Testing PDFParserService Text Chunking...")
    sample_text = "This is a long government Request for Proposal. It contains instructions for bidders. " * 30
    chunks = PDFParserService.chunk_text(sample_text, chunk_size=300, chunk_overlap=50)
    print(f"Generated {len(chunks)} text chunks from sample document text.")
    if len(chunks) > 0:
        print(f"Sample chunk: '{chunks[0][:100]}...'")
        print("[OK] Chunking verified.")
    else:
        print("[FAIL] Chunking failed.")
        return

    # 2. Test ChromaDB Vector Database Operations
    print("\n[2/4] Testing ChromaDB Vector Store operations...")
    try:
        test_id = f"test_doc_{uuid.uuid4().hex[:8]}"
        test_text = "BidForge AI provides proposal auto-generation using retrieval augmented generation."
        test_metadata = {"category": "test", "kb_id": "test_kb_123"}
        
        print(f"Adding text chunk with ID '{test_id}' to vector store...")
        add_to_vector_store(test_text, test_metadata, test_id)
        
        print("Querying vector store for 'proposal auto-generation'...")
        results = query_vector_store("proposal auto-generation", n_results=1, category_filter="test")
        
        if len(results) > 0 and results[0]["id"] == test_id:
            print(f"Match found! Retrieved Document: '{results[0]['document']}'")
            print(f"Match distance: {results[0]['distance']}")
            
            print(f"Cleaning up: deleting ID '{test_id}' from vector store...")
            delete_from_vector_store(test_id)
            print("[OK] ChromaDB operations verified.")
        else:
            print("[FAIL] Vector store retrieval mismatch or failed.")
            return
    except Exception as e:
        print(f"[FAIL] ChromaDB operations error: {e}")
        return

    # 3. Test Export Service (DOCX generation)
    print("\n[3/4] Testing ExportService (DOCX Compilation)...")
    try:
        export_title = "Test Proposal Response"
        export_sections = [
            {"title": "Section 1.0 Executive Summary", "content": "## Summary\nThis is a **bold** summary paragraph highlighting our core competencies and capabilities. We have *established* guidelines for cloud engineering."},
            {"title": "Section 2.0 Technical Approach", "content": "## Technical Plan\nOur technical plan includes the following steps:\n- Establish a virtual network container.\n- Migrate local files.\n- Run verification scripts."}
        ]
        export_path = "./test_output_proposal.docx"
        
        print(f"Compiling word document to '{export_path}'...")
        ExportService.generate_docx(export_title, export_sections, export_path)
        
        if os.path.exists(export_path) and os.path.getsize(export_path) > 0:
            print(f"DOCX created successfully. File size: {os.path.getsize(export_path)} bytes.")
            # Cleanup
            os.remove(export_path)
            print("[OK] DOCX Export verified.")
        else:
            print("[FAIL] Export failed. File not created or empty.")
            return
    except Exception as e:
        print(f"[FAIL] DOCX Export error: {e}")
        return

    # 4. Test AI Service Mocks / Operations
    print("\n[4/4] Testing AIService Prompt Builders & Outputs...")
    try:
        # Mocked or live run depending on API Key
        mock_checklist = AIService.generate_compliance_checklist("RFP Requirement: The contractor must provide a Project Manager with PMP certification.")
        print(f"Extracted compliance checklist items count: {len(mock_checklist)}")
        for idx, item in enumerate(mock_checklist):
            print(f"  Item {idx+1}: [{item.get('requirement_code', 'N/A')}] - {item.get('description')}")
        
        mock_response = AIService.generate_proposal_section(
            rfp_title="Cloud Migration RFP",
            section_title="Technical Approach",
            section_requirements="Explain migration stages.",
            kb_chunks=["Our migration methodology contains assessment, pilot run, cutover, and maintenance stages."]
        )
        print(f"Generated text sample:\n---\n{mock_response[:200]}...\n---")
        print("[OK] AIService workflow verified.")
    except Exception as e:
        print(f"[FAIL] AIService error: {e}")
        return

    print("\n==================================================")
    print("        ALL SERVICE TESTS COMPLETED SUCCESSFULLY   ")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
