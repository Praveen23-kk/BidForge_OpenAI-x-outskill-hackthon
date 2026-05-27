from datetime import date, datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict
from uuid import UUID


class RFPBase(BaseModel):
    title: str
    description: Optional[str] = None
    issuing_agency: Optional[str] = None
    solicitation_number: Optional[str] = None
    release_date: Optional[date] = None
    submission_deadline: Optional[datetime] = None


class RFPCreate(RFPBase):
    pass


class RFPUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    issuing_agency: Optional[str] = None
    solicitation_number: Optional[str] = None
    release_date: Optional[date] = None
    submission_deadline: Optional[datetime] = None
    status: Optional[str] = None
    parsed_sections: Optional[List[Dict[str, Any]]] = None


class RFPResponse(RFPBase):
    id: UUID
    raw_file_url: Optional[str] = None
    parsed_sections: Optional[List[Dict[str, Any]]] = None
    status: str
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
