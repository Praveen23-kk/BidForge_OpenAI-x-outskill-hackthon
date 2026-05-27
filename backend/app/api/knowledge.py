from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, status
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
import uuid

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.knowledge import KnowledgeBase
from app.schemas.knowledge import KnowledgeBaseResponse
from app.services.parser_service import PDFParserService
from app.core.vector_store import add_to_vector_store, delete_from_vector_store

router = APIRouter()

UPLOAD_DIR = "./uploads/knowledge"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def process_knowledge_document_task(kb_id: uuid.UUID, file_path: str, db_session_factory):
    """
    Background worker task to extract knowledge base document text, 
    generate embeddings, and add them to ChromaDB.
    """
    db = db_session_factory()
    try:
        kb_item = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if not kb_item:
            return

        # Check extension
        text_content = ""
        if file_path.endswith(".pdf"):
            full_text, _ = PDFParserService.extract_text_and_pages(file_path)
            text_content = full_text
        elif file_path.endswith(".txt"):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text_content = f.read()
        else:
            # Fallback for unsupported/plain files
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text_content = f.read()

        kb_item.raw_text = text_content

        # Chunk and embed
        chunks = PDFParserService.chunk_text(text_content)
        
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{kb_id}_chunk_{idx}"
            metadata = {
                "kb_id": str(kb_id),
                "title": kb_item.title,
                "category": kb_item.category,
                "chunk_index": idx
            }
            # Add to ChromaDB vector store
            add_to_vector_store(chunk, metadata, chunk_id)

        kb_item.embedding_status = "processed"
        db.commit()
    except Exception as e:
        db.rollback()
        kb_item = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if kb_item:
            kb_item.embedding_status = "failed"
            db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def upload_knowledge(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    category: str = Form(...),  # 'past_proposal', 'case_study', 'resume', 'boilerplates'
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Uploads a knowledge base file (PDF or TXT) and processes it 
    into ChromaDB embeddings in the background.
    """
    if category not in ['past_proposal', 'case_study', 'resume', 'boilerplates']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category specified."
        )

    # Save file
    file_id = uuid.uuid4()
    file_ext = os.path.splitext(file.filename)[1]
    saved_filename = f"{file_id}{file_ext}"
    dest_path = os.path.join(UPLOAD_DIR, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Save to database
    kb_item = KnowledgeBase(
        id=file_id,
        title=file.filename,
        category=category,
        file_url=dest_path,
        embedding_status="pending",
        created_by=current_user.id
    )
    db.add(kb_item)
    db.commit()
    db.refresh(kb_item)

    # Trigger background worker
    from app.core.database import SessionLocal
    background_tasks.add_task(process_knowledge_document_task, kb_item.id, dest_path, SessionLocal)

    return kb_item


@router.get("/", response_model=List[KnowledgeBaseResponse])
def list_knowledge(
    category: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all knowledge base assets."""
    query = db.query(KnowledgeBase).filter(KnowledgeBase.created_by == current_user.id)
    if category:
        query = query.filter(KnowledgeBase.category == category)
    return query.order_by(KnowledgeBase.created_at.desc()).all()


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_knowledge(
    asset_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes knowledge source and all corresponding embeddings in ChromaDB."""
    kb_item = db.query(KnowledgeBase).filter(KnowledgeBase.id == asset_id).first()
    if not kb_item:
        raise HTTPException(status_code=404, detail="Knowledge item not found")

    # 1. Delete file
    if kb_item.file_url and os.path.exists(kb_item.file_url):
        try:
            os.remove(kb_item.file_url)
        except OSError:
            pass

    # 2. Delete embeddings in ChromaDB
    # ChromaDB delete allows deleting by where filter metadata
    try:
        from app.core.vector_store import get_knowledge_collection
        collection = get_knowledge_collection()
        collection.delete(where={"kb_id": str(asset_id)})
    except Exception:
        # Ignore errors if ChromaDB delete fails
        pass

    # 3. Delete DB record
    db.delete(kb_item)
    db.commit()
    return None


@router.post("/seed", response_model=List[KnowledgeBaseResponse], status_code=status.HTTP_201_CREATED)
def seed_knowledge(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Seeds three sample reference assets into the Vector library for demo and RAG queries.
    """
    seeds = [
        {
            "title": "Telemetry_Bids_Municipal_Transit_2025.txt",
            "category": "past_proposal",
            "text": "SmartTransit Solutions Inc. successfully delivered the 2025 Transit Telemetry Upgrade for Metro City. The system utilized robust IoT gateway gateways to stream GPS coordinates at 100ms intervals over cellular 5G networks, ensuring real-time vehicle positioning. The platform achieved 99.995% uptime and fully conformed to municipal security protocols, integrating directly into the city's smart traffic grid."
        },
        {
            "title": "CV_Dr_Sarah_Chen_IoT_Architect.txt",
            "category": "resume",
            "text": "Dr. Sarah Chen is a Principal IoT Architect with over 15 years of experience in real-time embedded systems, telematics, and edge computing. She holds a Ph.D. in Computer Engineering. She has designed high-scale IoT networks for five major municipal transit systems, implementing sub-second latency telemetry streams and robust cybersecurity architectures. Dr. Chen is certified in ISO 27001 cybersecurity implementations."
        },
        {
            "title": "BidForge_Corporate_SLA_and_Cybersecurity_Framework.txt",
            "category": "boilerplates",
            "text": "SmartTransit Inc. operates a comprehensive Cybersecurity and Governance Framework certified under the ISO 27001 standard. All transit telemetry systems employ AES-256 encryption for data at rest and TLS 1.3 for data in transit. We guarantee a 99.99% system availability SLA uptime for all cloud hosting options. Support SLA commitments include a 15-minute response for Severity 1 outages, with full remediation path deployment in under 2 hours. Our cold storage policies support secure, immutable data retention for 7 years."
        }
    ]
    
    created_items = []
    
    for item in seeds:
        # Check if already seeded
        existing = db.query(KnowledgeBase).filter(
            KnowledgeBase.title == item["title"],
            KnowledgeBase.created_by == current_user.id
        ).first()
        if existing:
            created_items.append(existing)
            continue
            
        file_id = uuid.uuid4()
        dest_path = f"./uploads/knowledge/{file_id}.txt"
        
        # Save file to disk
        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(item["text"])
            
        kb_item = KnowledgeBase(
            id=file_id,
            title=item["title"],
            category=item["category"],
            file_url=dest_path,
            raw_text=item["text"],
            embedding_status="processed",
            created_by=current_user.id
        )
        db.add(kb_item)
        db.commit()
        db.refresh(kb_item)
        
        # Add to vector store directly
        chunks = PDFParserService.chunk_text(item["text"])
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{file_id}_chunk_{idx}"
            metadata = {
                "kb_id": str(file_id),
                "title": kb_item.title,
                "category": kb_item.category,
                "chunk_index": idx
            }
            add_to_vector_store(chunk, metadata, chunk_id)
            
        created_items.append(kb_item)
        
    return created_items
