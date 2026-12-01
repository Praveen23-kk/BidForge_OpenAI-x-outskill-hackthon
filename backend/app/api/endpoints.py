from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import uuid
import os
import shutil

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.rfp import RFP
from app.models.proposal import Proposal
from app.models.compliance import ComplianceItem

from app.services.parser_service import PDFParserService
from app.services.ai_service import AIService
from app.services.retrieval import retrieve_sources, to_citations

router = APIRouter()

UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# Request schemas
class ParseRFPRequest(BaseModel):
    rfp_id: uuid.UUID


class GenerateProposalRequest(BaseModel):
    proposal_id: uuid.UUID
    section_id: str
    section_title: str
    requirements: Optional[str] = None
    additional_context: Optional[str] = None


class ComplianceCheckRequest(BaseModel):
    proposal_id: uuid.UUID


# 1. POST /upload-rfp
@router.post("/upload-rfp", status_code=status.HTTP_201_CREATED)
async def upload_rfp(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accepts RFP PDF file upload and saves it to local disk storage, 
    returning the created RFP database record.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF documents are supported."
        )

    file_id = uuid.uuid4()
    saved_filename = f"{file_id}.pdf"
    dest_path = os.path.join(UPLOAD_DIR, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    rfp = RFP(
        id=file_id,
        title=file.filename,
        raw_file_url=dest_path,
        status="uploaded",
        created_by=current_user.id
    )
    db.add(rfp)
    db.commit()
    db.refresh(rfp)

    return {
        "rfp_id": rfp.id,
        "title": rfp.title,
        "status": rfp.status,
        "created_at": rfp.created_at
    }


# 2. POST /parse-rfp
@router.post("/parse-rfp")
def parse_rfp(
    req: ParseRFPRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Extracts text using PyMuPDF and structures layouts/compliance rules 
    via OpenAI prompts, saving results directly to PostgreSQL.
    """
    rfp = db.query(RFP).filter(RFP.id == req.rfp_id).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP not found")

    rfp.status = "parsing"
    db.commit()

    try:
        # Extract text and TOC outline bookmarks
        full_text, _ = PDFParserService.extract_text_and_pages(rfp.raw_file_url)
        outline_toc = PDFParserService.get_pdf_toc(rfp.raw_file_url)

        # Parse sections
        if outline_toc:
            sections_list = [
                {"id": f"sec_{idx}", "title": item["title"], "page": item["page"], "requirements": f"Address specifications on page {item['page']}."}
                for idx, item in enumerate(outline_toc)
            ]
        else:
            sections_list = AIService.parse_rfp_structure_with_llm(full_text)

        # Parse compliance rules list
        compliance_checklist = AIService.generate_compliance_checklist(full_text)
        for item in compliance_checklist:
            comp_item = ComplianceItem(
                rfp_id=rfp.id,
                requirement_code=item.get("requirement_code"),
                description=item.get("description"),
                mandatory=item.get("mandatory", True),
                status="unresolved"
            )
            db.add(comp_item)

        rfp.parsed_sections = sections_list
        rfp.status = "completed"
        db.commit()
        db.refresh(rfp)

        return {
            "rfp_id": rfp.id,
            "status": rfp.status,
            "sections": rfp.parsed_sections,
            "compliance_items_count": len(compliance_checklist)
        }
    except Exception as e:
        db.rollback()
        rfp.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Parsing failed: {str(e)}")


# 3. POST /generate-proposal
@router.post("/generate-proposal")
def generate_proposal(
    req: GenerateProposalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    RAG Proposal Writer.
    Queries vector library for background contexts, 
    triggers OpenAI co-writing prompts, and updates draft content.
    """
    proposal = db.query(Proposal).filter(Proposal.id == req.proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    search_query = f"{req.section_title} {req.requirements or ''}"
    sources = retrieve_sources(search_query, n_results=4)
    citations = to_citations(sources)

    draft_text = AIService.generate_proposal_section(
        rfp_title=proposal.rfp.title,
        section_title=req.section_title,
        section_requirements=req.requirements or "Address specifications.",
        kb_chunks=[source["text"] for source in sources],
        additional_context=req.additional_context,
        source_titles=[source["title"] for source in sources]
    )

    current_drafts = dict(proposal.draft_content or {})
    current_drafts[req.section_id] = draft_text
    proposal.draft_content = current_drafts
    current_citations = dict(proposal.citations or {})
    current_citations[req.section_id] = citations
    proposal.citations = current_citations
    db.commit()
    db.refresh(proposal)

    return {
        "proposal_id": proposal.id,
        "section_id": req.section_id,
        "drafted_content": draft_text,
        "citations": citations
    }


# 4. POST /compliance-check
@router.post("/compliance-check")
def compliance_check(
    req: ComplianceCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Runs compliance checks audits.
    Compares drafted markdown texts against parsed solicitation rules,
    saving status tags and remediation suggestion details in SQL.
    """
    proposal = db.query(Proposal).filter(Proposal.id == req.proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    comp_items = db.query(ComplianceItem).filter(ComplianceItem.rfp_id == proposal.rfp_id).all()
    if not comp_items:
        return []

    drafts = proposal.draft_content or {}
    full_proposal_text = "\n\n".join(drafts.values())

    serialized_items = [
        {
            "requirement_code": item.requirement_code,
            "description": item.description,
            "mandatory": item.mandatory
        }
        for item in comp_items
    ]

    audit_results = AIService.verify_proposal_compliance(full_proposal_text, serialized_items)
    results_map = {res.get("requirement_code"): res for res in audit_results}

    for item in comp_items:
        code = item.requirement_code
        if code in results_map:
            res = results_map[code]
            item.status = res.get("status", "unresolved")
            item.remediation_suggestion = res.get("remediation_suggestion")
            item.verified_proposal_id = proposal.id

    db.commit()

    return [
        {
            "id": item.id,
            "requirement_code": item.requirement_code,
            "description": item.description,
            "status": item.status,
            "remediation_suggestion": item.remediation_suggestion
        }
        for item in comp_items
      ]


# 5. GET /proposal/{id}
@router.get("/proposal/{id}")
def get_proposal(
    id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves full draft texts and status for a proposal response."""
    proposal = db.query(Proposal).filter(Proposal.id == id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
        
    return {
        "proposal_id": proposal.id,
        "rfp_id": proposal.rfp_id,
        "title": proposal.title,
        "status": proposal.status,
        "draft_content": proposal.draft_content,
        "updated_at": proposal.updated_at
    }


# 6. POST /proposal/{id}/export
@router.post("/proposal/{id}/export")
def export_proposal(
    id: uuid.UUID,
    format: str = "docx",  # docx or pdf
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Compiles draft sections and exports the proposal as DOCX or PDF.
    """
    from fastapi.responses import FileResponse
    from app.services.export_service import ExportService

    proposal = db.query(Proposal).filter(Proposal.id == id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # Order sections matching RFP outline
    sections_data = []
    rfp_sections = proposal.rfp.parsed_sections or []
    drafts = proposal.draft_content or {}

    if rfp_sections:
        for sec in rfp_sections:
            sec_id = sec.get("id")
            if sec_id in drafts:
                sections_data.append({
                    "title": sec.get("title", "Section"),
                    "content": drafts[sec_id]
                })
    else:
        for key, value in drafts.items():
            sections_data.append({
                "title": key.replace("_", " ").title(),
                "content": value
            })

    if not sections_data:
        raise HTTPException(
            status_code=400, 
            detail="Cannot export empty proposal. Write at least one section first."
        )

    export_dir = "./exports"
    os.makedirs(export_dir, exist_ok=True)

    format_lower = format.lower()
    if format_lower == "docx":
        file_path = os.path.join(export_dir, f"{proposal.id}.docx")
        ExportService.generate_docx(proposal.title, sections_data, file_path)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{proposal.title.replace(' ', '_')}.docx"
    elif format_lower == "pdf":
        file_path = os.path.join(export_dir, f"{proposal.id}.pdf")
        ExportService.generate_pdf(proposal.title, sections_data, file_path)
        media_type = "application/pdf"
        filename = f"{proposal.title.replace(' ', '_')}.pdf"
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Supported formats: docx, pdf")

    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=filename
    )
