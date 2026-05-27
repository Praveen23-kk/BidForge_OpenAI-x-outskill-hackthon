from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from uuid import UUID


class KnowledgeBaseBase(BaseModel):
    title: str
    category: str  # 'past_proposal', 'case_study', 'resume', 'boilerplates'


class KnowledgeBaseCreate(KnowledgeBaseBase):
    pass


class KnowledgeBaseResponse(KnowledgeBaseBase):
    id: UUID
    file_url: Optional[str] = None
    embedding_status: str
    created_by: Optional[UUID] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
