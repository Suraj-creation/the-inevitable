"""
Document Routes
================
Upload, manage, and query documents via the Agentic RAG pipeline.

The dual-path retrieval system:
- Path A: PageIndex (reasoning-based tree search) — for long PDFs/textbooks
- Path B: Qdrant (vector search + FlashRank reranking) — for cross-document queries
- The Agentic RAG orchestrator chooses the optimal path per query.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.models import ContentType, Document, User
from app.schemas.schemas import (
    DocumentResponse,
    RAGQueryRequest,
    RAGResponse,
    RAGResult,
)

router = APIRouter()

# Map MIME types to internal content types
_MIME_MAP: dict[str, ContentType] = {
    "application/pdf": ContentType.PDF,
    "application/msword": ContentType.DOCUMENT,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ContentType.DOCUMENT,
    "text/plain": ContentType.TEXT,
    "text/markdown": ContentType.TEXT,
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document for RAG processing",
)
async def upload_document(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """
    Upload a document (PDF, DOCX, TXT, MD). Processing pipeline:

    1. File validation & storage (MinIO / local filesystem)
    2. Text extraction (PyMuPDF for PDFs, python-docx for DOCX)
    3. PageIndex tree construction (reasoning-based indexing for long docs)
    4. Vector embedding & Qdrant upsert (for cross-document search)
    5. Metadata extraction (page count, word count, structure)

    Processing happens asynchronously via Celery workers.
    """
    # Validate MIME type
    content_type_str = file.content_type or "application/octet-stream"
    doc_type = _MIME_MAP.get(content_type_str)
    if not doc_type:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {content_type_str}. "
            f"Supported: PDF, DOCX, TXT, MD",
        )

    # Read file for size check
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)} MB",
        )

    # TODO: Store file to MinIO / local filesystem
    # file_path = await storage_service.store(content, file.filename, current_user.id)
    file_path = f"uploads/{current_user.id}/{file.filename}"

    doc = Document(
        user_id=current_user.id,
        title=file.filename or "Untitled",
        content_type=doc_type,
        file_path=file_path,
        file_size_bytes=len(content),
        is_processed=False,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    # TODO: Dispatch Celery task for async processing
    # process_document.delay(str(doc.id))

    return DocumentResponse.model_validate(doc)


@router.get(
    "/",
    response_model=list[DocumentResponse],
    summary="List user's documents",
)
async def list_documents(
    content_type: str | None = None,
    is_processed: bool | None = None,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    """List all documents uploaded by the current user."""
    query = select(Document).where(Document.user_id == current_user.id)

    if content_type:
        query = query.where(Document.content_type == content_type)
    if is_processed is not None:
        query = query.where(Document.is_processed == is_processed)

    query = query.order_by(Document.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    docs = result.scalars().all()
    return [DocumentResponse.model_validate(d) for d in docs]


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document details",
)
async def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """Get a single document with its processing status."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentResponse.model_validate(doc)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document",
)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a document and its associated indexes (PageIndex tree + Qdrant vectors)."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # TODO: Remove from MinIO / filesystem
    # await storage_service.delete(doc.file_path)
    # TODO: Remove vectors from Qdrant
    # await qdrant_service.delete_by_document(document_id)

    await db.delete(doc)
    await db.flush()


@router.post(
    "/query",
    response_model=RAGResponse,
    summary="Query documents via Agentic RAG",
)
async def query_documents(
    data: RAGQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RAGResponse:
    """
    Query the user's document corpus using the Agentic RAG pipeline.

    The orchestrator automatically selects the optimal retrieval strategy:
    - **pageindex**: Reasoning-based tree traversal for single long documents (98.7% accuracy)
    - **vector**: Qdrant vector search + FlashRank reranking for cross-document queries
    - **hybrid**: Both strategies combined and re-ranked

    The `retrieval_strategy` field can override automatic selection:
    - `auto` (default): Agent decides based on query analysis
    - `pageindex`: Force reasoning-based retrieval
    - `vector`: Force vector-based retrieval
    - `hybrid`: Force both paths
    """
    # Validate document IDs if provided
    if data.document_ids:
        result = await db.execute(
            select(Document.id).where(
                Document.id.in_(data.document_ids),
                Document.user_id == current_user.id,
                Document.is_processed == True,
            )
        )
        valid_ids = {row[0] for row in result.all()}
        invalid = set(data.document_ids) - valid_ids
        if invalid:
            raise HTTPException(
                status_code=400,
                detail=f"Documents not found or not processed: {[str(i) for i in invalid]}",
            )

    # TODO: Invoke Agentic RAG orchestrator
    # rag_service = AgenticRAGService(db=db, user_id=current_user.id)
    # results = await rag_service.query(
    #     query=data.query,
    #     document_ids=data.document_ids,
    #     max_results=data.max_results,
    #     strategy=data.retrieval_strategy,
    # )

    # Placeholder response
    return RAGResponse(
        results=[
            RAGResult(
                content="[Agentic RAG pipeline pending integration] "
                "PageIndex reasoning-based tree search + Qdrant vector search "
                "will be activated once the agent orchestration layer is built.",
                source="system",
                confidence=0.0,
                retrieval_method=data.retrieval_strategy or "auto",
            )
        ],
        strategy_used=data.retrieval_strategy or "auto",
        total_results=1,
    )
