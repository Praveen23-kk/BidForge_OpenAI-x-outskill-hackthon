from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, status
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
import uuid

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.rfp import RFP
from app.models.compliance import ComplianceItem
from app.schemas.rfp import RFPResponse, RFPUpdate
from app.services.parser_service import PDFParserService
from app.services.ai_service import AIService

router = APIRouter()

UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def process_rfp_document_task(rfp_id: uuid.UUID, file_path: str, db_session_factory):
    """
    Background worker task to extract text and structure compliance details from PDF.
    """
    db = db_session_factory()
    try:
        rfp = db.query(RFP).filter(RFP.id == rfp_id).first()
        if not rfp:
            return

        # 1. Extract text page-by-page
        full_text, pages_data = PDFParserService.extract_text_and_pages(file_path)
        
        # 2. Extract Table of Contents / Outline bookmarks (using PyMuPDF)
        outline_toc = PDFParserService.get_pdf_toc(file_path)
        
        # 3. Generate layout outline using LLM (if TOC empty, or combining both)
        if outline_toc:
            # Format TOC as initial sections list
            sections_list = [
                {"id": f"sec_{idx}", "title": item["title"], "page": item["page"], "requirements": f"Complete section based on page {item['page']} instructions."}
                for idx, item in enumerate(outline_toc)
            ]
        else:
            # Fallback to LLM structure extraction
            sections_list = AIService.parse_rfp_structure_with_llm(full_text)

        # 4. Generate Compliance Checklist
        compliance_checklist = AIService.generate_compliance_checklist(full_text)
        for item in compliance_checklist:
            comp_item = ComplianceItem(
                rfp_id=rfp_id,
                requirement_code=item.get("requirement_code"),
                description=item.get("description"),
                mandatory=item.get("mandatory", True),
                status="unresolved"
            )
            db.add(comp_item)

        # Update RFP entry
        rfp.parsed_sections = sections_list
        rfp.status = "completed"
        db.commit()
    except Exception as e:
        db.rollback()
        rfp = db.query(RFP).filter(RFP.id == rfp_id).first()
        if rfp:
            rfp.status = "failed"
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=RFPResponse, status_code=status.HTTP_201_CREATED)
async def upload_rfp(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Accepts a PDF document upload, saves it to disk, 
    and spawns a background thread to parse sections and compliance rules.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported."
        )

    # Save file
    file_id = uuid.uuid4()
    file_ext = os.path.splitext(file.filename)[1]
    saved_filename = f"{file_id}{file_ext}"
    dest_path = os.path.join(UPLOAD_DIR, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create RFP record in database
    rfp = RFP(
        id=file_id,
        title=file.filename,
        raw_file_url=dest_path,
        status="parsing",
        created_by=current_user.id
    )
    db.add(rfp)
    db.commit()
    db.refresh(rfp)

    # Queue background task (pass session maker function to generate a thread-safe db session)
    from app.core.database import SessionLocal
    background_tasks.add_task(process_rfp_document_task, rfp.id, dest_path, SessionLocal)

    return rfp


@router.get("/", response_model=List[RFPResponse])
def list_rfps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all uploaded RFPs for organization users."""
    # Standard query filtered by role/organization or user
    return db.query(RFP).filter(RFP.created_by == current_user.id).order_by(RFP.created_at.desc()).all()


@router.get("/{rfp_id}", response_model=RFPResponse)
def get_rfp(
    rfp_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves metadata and structure of a specific RFP."""
    rfp = db.query(RFP).filter(RFP.id == rfp_id).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP not found")
    return rfp


@router.delete("/{rfp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rfp(
    rfp_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes RFP records and removes uploaded files from disk."""
    rfp = db.query(RFP).filter(RFP.id == rfp_id).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP not found")
    
    # Remove file if it exists
    if rfp.raw_file_url and os.path.exists(rfp.raw_file_url):
        try:
            os.remove(rfp.raw_file_url)
        except OSError:
            pass

    db.delete(rfp)
    db.commit()
    return None


@router.post("/seed", response_model=RFPResponse, status_code=status.HTTP_201_CREATED)
def seed_rfp(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Seeds a sample smart city transit RFP for demo and testing purposes.
    """
    file_id = uuid.uuid4()
    
    sections_list = [
        {
            "id": "sec_1",
            "title": "1. Executive Summary",
            "page": 2,
            "requirements": "Provide a high-level summary of the vendor's qualifications, core competencies, and overview of the proposed smart city transit telemetry system."
        },
        {
            "id": "sec_2",
            "title": "2. Technical Architecture & IoT Gateway",
            "page": 5,
            "requirements": "Detail the technical design of the telemetry system. Address how IoT gateways stream vehicle coordinates at sub-second intervals and interface with municipal transit control."
        },
        {
            "id": "sec_3",
            "title": "3. Project Timeline & SLA Commitments",
            "page": 9,
            "requirements": "Outline the project rollout phases, milestones, and support commitments. Confirm 99.99% high availability SLA uptime and Severity 1 support response within 30 minutes."
        },
        {
            "id": "sec_4",
            "title": "4. Data Security & Cyber Governance",
            "page": 12,
            "requirements": "Explain security measures. Must provide ISO 27001 certification credentials, address encryption in transit, and outline the 7-year data retention compliance policy."
        }
    ]
    
    rfp = RFP(
        id=file_id,
        title="Smart_City_Municipal_Transit_RFP.pdf",
        raw_file_url="./uploads/mock_seed_rfp.pdf",
        status="completed",
        parsed_sections=sections_list,
        created_by=current_user.id
    )
    db.add(rfp)
    db.commit()
    
    # Add Compliance Items
    compliance_checklist = [
        {"code": "REQ-1", "desc": "The solution must support real-time telemetry streaming at sub-second intervals.", "mandatory": True},
        {"code": "REQ-2", "desc": "Vendor must provide ISO 27001 cybersecurity certification.", "mandatory": True},
        {"code": "REQ-3", "desc": "Data retention must be supported for at least 7 years in cold storage.", "mandatory": False},
        {"code": "REQ-4", "desc": "System must achieve 99.99% high availability SLA uptime.", "mandatory": True},
        {"code": "REQ-5", "desc": "Response time for Severity 1 outages must be under 30 minutes.", "mandatory": True}
    ]
    
    for item in compliance_checklist:
        comp_item = ComplianceItem(
            rfp_id=rfp.id,
            requirement_code=item["code"],
            description=item["desc"],
            mandatory=item["mandatory"],
            status="unresolved"
        )
        db.add(comp_item)
        
    db.commit()
    db.refresh(rfp)
    return rfp
