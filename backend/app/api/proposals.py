from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Dict
import json
import os
import uuid

from app.core import database
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.proposal import Proposal
from app.models.rfp import RFP
from app.schemas.proposal import ProposalResponse, ProposalCreate, ProposalUpdate, GenerateSectionRequest
from app.services.retrieval import retrieve_sources, to_citations
from app.services.ai_service import AIService
from app.services.export_service import ExportService

router = APIRouter()

EXPORT_DIR = "./exports"
os.makedirs(EXPORT_DIR, exist_ok=True)


@router.post("/", response_model=ProposalResponse, status_code=status.HTTP_201_CREATED)
def create_proposal(
    proposal_in: ProposalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Initializes a new proposal answer template linked to an RFP."""
    rfp = db.query(RFP).filter(RFP.id == proposal_in.rfp_id).first()
    if not rfp:
        raise HTTPException(status_code=404, detail="RFP not found")
        
    proposal = Proposal(
        rfp_id=proposal_in.rfp_id,
        title=proposal_in.title,
        status="draft",
        draft_content={},  # Start with empty dict of sections
        created_by=current_user.id
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return proposal


@router.get("/rfp/{rfp_id}", response_model=List[ProposalResponse])
def list_rfp_proposals(
    rfp_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all proposals associated with an RFP."""
    return db.query(Proposal).filter(
        Proposal.rfp_id == rfp_id,
        Proposal.created_by == current_user.id
    ).all()


@router.get("/{proposal_id}", response_model=ProposalResponse)
def get_proposal(
    proposal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves full status and contents of a specific proposal draft."""
    proposal = db.query(Proposal).filter(
        Proposal.id == proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return proposal


@router.patch("/{proposal_id}", response_model=ProposalResponse)
def update_proposal(
    proposal_id: uuid.UUID,
    proposal_in: ProposalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates proposal fields, status, or edits drafts manually."""
    proposal = db.query(Proposal).filter(
        Proposal.id == proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
        
    update_data = proposal_in.model_dump(exclude_unset=True)
    
    # Handle merge for draft_content dict if it is updated partial
    if "draft_content" in update_data and proposal.draft_content:
        merged_draft = dict(proposal.draft_content)
        merged_draft.update(update_data["draft_content"])
        proposal.draft_content = merged_draft
        del update_data["draft_content"]

    for field, value in update_data.items():
        setattr(proposal, field, value)
        
    db.commit()
    db.refresh(proposal)
    return proposal


def _store_section(proposal: Proposal, section_id: str, draft_text: str, citations: List[Dict]):
    """Saves a generated section and the sources it was written from."""
    current_drafts = dict(proposal.draft_content or {})
    current_drafts[section_id] = draft_text
    proposal.draft_content = current_drafts

    current_citations = dict(proposal.citations or {})
    current_citations[section_id] = citations
    proposal.citations = current_citations


def _sse(event: str, data: Dict) -> str:
    """Formats one server-sent event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/{proposal_id}/sections/generate", response_model=ProposalResponse)
def generate_proposal_section(
    proposal_id: uuid.UUID,
    req: GenerateSectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    RAG Proposal Section Writer.
    Queries ChromaDB for contextual snippets matching section instructions,
    combines with the prompt template, and saves the generated text together
    with the knowledge base sources it was written from.
    """
    proposal = db.query(Proposal).filter(
        Proposal.id == proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # Search text query is combination of title and section requirements
    search_query = f"{req.section_title} {req.requirements or ''}"

    # Query ChromaDB Vector database
    sources = retrieve_sources(search_query, n_results=5)

    # Trigger LLM generation
    draft_text = AIService.generate_proposal_section(
        rfp_title=proposal.rfp.title,
        section_title=req.section_title,
        section_requirements=req.requirements or "Address SOW needs.",
        kb_chunks=[source["text"] for source in sources],
        additional_context=req.additional_context,
        source_titles=[source["title"] for source in sources]
    )

    # Store draft and its sources back in database
    _store_section(proposal, req.section_id, draft_text, to_citations(sources))

    db.commit()
    db.refresh(proposal)
    return proposal


@router.post("/{proposal_id}/sections/generate/stream")
def stream_proposal_section(
    proposal_id: uuid.UUID,
    req: GenerateSectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Streaming RAG Proposal Section Writer (server-sent events).
    Events, in order:
      - "sources": the knowledge base sources retrieved for the section
      - "token":   one fragment of the draft text (repeated)
      - "done":    the full draft, sent after it has been saved
      - "error":   sent instead of "done" if generation or saving fails
    """
    proposal = db.query(Proposal).filter(
        Proposal.id == proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    rfp_title = proposal.rfp.title
    search_query = f"{req.section_title} {req.requirements or ''}"
    sources = retrieve_sources(search_query, n_results=5)
    citations = to_citations(sources)

    def event_stream():
        yield _sse("sources", {"section_id": req.section_id, "citations": citations})
        try:
            pieces = []
            for piece in AIService.stream_proposal_section(
                rfp_title=rfp_title,
                section_title=req.section_title,
                section_requirements=req.requirements or "Address SOW needs.",
                kb_chunks=[source["text"] for source in sources],
                additional_context=req.additional_context,
                source_titles=[source["title"] for source in sources]
            ):
                pieces.append(piece)
                yield _sse("token", {"text": piece})
            draft_text = "".join(pieces)

            # The request's session may already be closed while streaming, so save with a new one
            session = database.SessionLocal()
            try:
                saved = session.query(Proposal).filter(Proposal.id == proposal_id).first()
                if saved:
                    _store_section(saved, req.section_id, draft_text, citations)
                    session.commit()
            finally:
                session.close()

            yield _sse("done", {"section_id": req.section_id, "content": draft_text})
        except Exception as e:
            yield _sse("error", {"detail": str(e)})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.post("/{proposal_id}/export")
def export_proposal(
    proposal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generates a structured DOCX Word file compiling all drafted proposal sections,
    and returns it as a download attachment.
    """
    proposal = db.query(Proposal).filter(
        Proposal.id == proposal_id,
        Proposal.created_by == current_user.id
    ).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # Order sections matching RFP order if available
    sections_data = []
    
    # Look at RFP structure to order sections correctly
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
        # Fallback to simple keys
        for key, value in drafts.items():
            sections_data.append({
                "title": key.replace("_", " ").title(),
                "content": value
            })

    if not sections_data:
        raise HTTPException(
            status_code=400,
            detail="Cannot export empty proposal. Draft at least one section first."
        )

    # Save to disk
    file_path = os.path.join(EXPORT_DIR, f"{proposal.id}.docx")
    ExportService.generate_docx(proposal.title, sections_data, file_path)

    # Return File Response
    filename = f"{proposal.title.replace(' ', '_')}_proposal.docx"
    return FileResponse(
        path=file_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename
    )
