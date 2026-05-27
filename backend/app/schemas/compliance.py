from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from uuid import UUID


class ComplianceItemBase(BaseModel):
    requirement_code: Optional[str] = None
    description: str
    mandatory: bool = True


class ComplianceItemCreate(ComplianceItemBase):
    rfp_id: UUID


class ComplianceItemUpdate(BaseModel):
    status: Optional[str] = None  # unresolved, met, partial, failed
    remediation_suggestion: Optional[str] = None
    verified_proposal_id: Optional[UUID] = None


class ComplianceItemResponse(ComplianceItemBase):
    id: UUID
    rfp_id: UUID
    status: str
    remediation_suggestion: Optional[str] = None
    verified_proposal_id: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ComplianceVerifyRequest(BaseModel):
    proposal_id: UUID
