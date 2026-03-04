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

    # Store file to local filesystem (MinIO integration available via config)
    import os
    upload_dir = os.path.join("uploads", str(current_user.id))
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, file.filename or "untitled")
    with open(file_path, "wb") as f:
        f.write(content)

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

    # Dispatch Celery task for async document processing
    try:
        from app.tasks.document_tasks import process_document_task
        process_document_task.delay(str(doc.id), file_path)
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning(
            f"Celery task dispatch failed (will retry manually): {exc}"
        )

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

    # Remove from filesystem
    if doc.file_path:
        import os
        try:
            if os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except OSError as e:
            import logging
            logging.getLogger(__name__).warning(f"File removal failed: {e}")

    # Remove vectors from Qdrant
    try:
        from app.services.rag_service import VectorSearchService
        vs = VectorSearchService()
        await vs.delete_by_document(str(document_id))
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning(f"Vector cleanup failed: {exc}")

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

    # Invoke Agentic RAG orchestrator
    try:
        from app.services.rag_service import (
            AgenticRAGOrchestrator,
            RetrievalStrategy,
        )

        orchestrator = AgenticRAGOrchestrator()
        strategy_enum = RetrievalStrategy(data.retrieval_strategy or "auto")
        rag_result = await orchestrator.query(
            query=data.query,
            user_id=current_user.id,
            document_ids=data.document_ids,
            max_results=data.max_results or 5,
            strategy=strategy_enum,
        )

        return RAGResponse(
            results=[
                RAGResult(
                    content=r.content,
                    source=r.source,
                    confidence=r.confidence,
                    retrieval_method=r.retrieval_method,
                )
                for r in rag_result.results
            ],
            strategy_used=rag_result.strategy_used.value
                if hasattr(rag_result.strategy_used, "value")
                else str(rag_result.strategy_used),
            total_results=rag_result.total_candidates,
        )
    except Exception as exc:
        import logging
        logging.getLogger(__name__).error(f"RAG query failed: {exc}")
        return RAGResponse(
            results=[
                RAGResult(
                    content=f"RAG query failed: {str(exc)}. "
                    "Please ensure documents are processed first.",
                    source="error",
                    confidence=0.0,
                    retrieval_method=data.retrieval_strategy or "auto",
                )
            ],
            strategy_used=data.retrieval_strategy or "auto",
            total_results=0,
        )
