import uuid
from sqlalchemy import Column, String, Text, Date, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class RFP(Base):
    __tablename__ = "rfps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    issuing_agency = Column(String(255), nullable=True)
    solicitation_number = Column(String(100), nullable=True)
    release_date = Column(Date, nullable=True)
    submission_deadline = Column(DateTime(timezone=True), nullable=True)
    raw_file_url = Column(String(512), nullable=True)  # URL/path to local or S3 PDF
    parsed_sections = Column(JSON, nullable=True)    # Hierarchical RFP layout parsed by LLM
    status = Column(String(50), default="uploaded")    # uploaded, parsing, completed, failed
    
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    proposals = relationship("Proposal", back_populates="rfp", cascade="all, delete-orphan")
    compliance_items = relationship("ComplianceItem", back_populates="rfp", cascade="all, delete-orphan")
