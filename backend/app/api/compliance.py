from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import uuid

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.proposal import Proposal
from app.models.compliance import ComplianceItem
from app.schemas.compliance import ComplianceItemResponse, ComplianceVerifyRequest
from app.services.ai_service import AIService

router = APIRouter()


@router.get("/rfp/{rfp_id}", response_model=List[ComplianceItemResponse])
def get_rfp_compliance_items(
    rfp_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves the parsed compliance checklist items for an RFP."""
    return db.query(ComplianceItem).filter(ComplianceItem.rfp_id == rfp_id).all()


@router.post("/verify", response_model=List[ComplianceItemResponse])
def verify_proposal_compliance(
    req: ComplianceVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Audit Check.
    Combines all proposal draft texts and runs them through OpenAI audit
    to check if compliance requirements are met, updating their statuses.
    """
    proposal = db.query(Proposal).filter(
        Proposal.id == req.proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # 1. Fetch compliance checklist items
    comp_items = db.query(ComplianceItem).filter(ComplianceItem.rfp_id == proposal.rfp_id).all()
    if not comp_items:
        return []

    # 2. Merge all drafted sections into a single corpus text
    drafts = proposal.draft_content or {}
    full_proposal_text = ""
    for sec_id, content in drafts.items():
        full_proposal_text += f"\n\n--- SECTION ---\n{content}"

    # 3. Format compliance items for LLM prompt
    serialized_items = [
        {
            "requirement_code": item.requirement_code,
            "description": item.description,
            "mandatory": item.mandatory
        }
        for item in comp_items
    ]

    # 4. Trigger AI verification
    audit_results = AIService.verify_proposal_compliance(full_proposal_text, serialized_items)

    # 5. Update compliance records in DB
    results_map = {res.get("requirement_code"): res for res in audit_results}
    
    for item in comp_items:
        code = item.requirement_code
        if code in results_map:
            audit_res = results_map[code]
            item.status = audit_res.get("status", "unresolved")
            item.remediation_suggestion = audit_res.get("remediation_suggestion")
            item.verified_proposal_id = proposal.id
            
    db.commit()
    
    # Reload and return updated items
    return db.query(ComplianceItem).filter(ComplianceItem.rfp_id == proposal.rfp_id).all()
