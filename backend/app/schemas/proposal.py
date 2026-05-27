from datetime import datetime
from typing import Optional, Dict, Any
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


class ProposalResponse(ProposalBase):
    id: UUID
    status: str
    draft_content: Optional[Dict[str, str]] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GenerateSectionRequest(BaseModel):
    section_id: str
    section_title: str
    requirements: Optional[str] = None
    additional_context: Optional[str] = None
