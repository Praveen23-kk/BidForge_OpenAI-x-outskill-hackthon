from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, ConfigDict
from uuid import UUID


class ProposalBase(BaseModel):
    title: str
    rfp_id: UUID


class ProposalCreate(ProposalBase):
    pass


class ProposalUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    draft_content: Optional[Dict[str, str]] = None  # section_id -> markdown text


class Citation(BaseModel):
    index: int  # the [n] number the draft text cites
    chunk_id: Optional[str] = None
    kb_id: Optional[str] = None
    title: str
    category: Optional[str] = None
    chunk_index: Optional[int] = None
    distance: Optional[float] = None
    snippet: str = ""


class ProposalResponse(ProposalBase):
    id: UUID
    status: str
    draft_content: Optional[Dict[str, str]] = None
    citations: Optional[Dict[str, List[Citation]]] = None  # section_id -> sources
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateSectionRequest(BaseModel):
    section_id: str
    section_title: str
    requirements: Optional[str] = None
    additional_context: Optional[str] = None
