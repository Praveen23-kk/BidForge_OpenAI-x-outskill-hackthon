import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class ComplianceItem(Base):
    __tablename__ = "compliance_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rfp_id = Column(UUID(as_uuid=True), ForeignKey("rfps.id", ondelete="CASCADE"), nullable=False)
    requirement_code = Column(String(50), nullable=True)  # e.g., "R-4.2.1"
    description = Column(Text, nullable=False)
    mandatory = Column(Boolean, default=True)
    status = Column(String(50), default="unresolved")  # unresolved, met, partial, failed
    remediation_suggestion = Column(Text, nullable=True)
    
    verified_proposal_id = Column(UUID(as_uuid=True), ForeignKey("proposals.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    rfp = relationship("RFP", back_populates="compliance_items")
    verified_proposal = relationship("Proposal", back_populates="compliance_items")
