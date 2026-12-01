from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine, ensure_schema

# Ensure SQLAlchemy models are registered
from app.models.user import User
from app.models.rfp import RFP
from app.models.knowledge import KnowledgeBase
from app.models.proposal import Proposal
from app.models.compliance import ComplianceItem

# Import modular API routers
from app.api.auth import router as auth_router
from app.api.rfps import router as rfps_router
from app.api.knowledge import router as knowledge_router
from app.api.proposals import router as proposals_router
from app.api.compliance import router as compliance_router
from app.api.endpoints import router as endpoints_router

# Automatic database tables creation
try:
    Base.metadata.create_all(bind=engine)
    ensure_schema()
except Exception as e:
    print(f"Database connection or table creation failed: {e}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Open to client interfaces during MVP testing
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers under /api/v1 prefix
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(rfps_router, prefix="/api/v1/rfps", tags=["rfps"])
app.include_router(knowledge_router, prefix="/api/v1/knowledge", tags=["knowledge"])
app.include_router(proposals_router, prefix="/api/v1/proposals", tags=["proposals"])
app.include_router(compliance_router, prefix="/api/v1/compliance", tags=["compliance"])
app.include_router(endpoints_router, prefix="/api/v1")


@app.get("/status")
def status_check():
    return {
        "status": "online",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION
    }
