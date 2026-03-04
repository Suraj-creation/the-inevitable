"""
Document Processing Tasks
==========================
Celery tasks for asynchronous document processing pipeline:

1. Extract text from uploaded files (PDF, DOCX, TXT, MD)
2. Build PageIndex tree (reasoning-based indexing)
3. Chunk → Embed → Qdrant upsert (vector-based retrieval)
4. Update document status in PostgreSQL

These run in Celery workers to avoid blocking the API.
"""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

from celery import shared_task

logger = logging.getLogger(__name__)


# ── Text Extraction ─────────────────────────────────────────────


def _extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file using PyPDF2 or pdfplumber."""
    try:
        import pdfplumber

        text_parts: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n\n".join(text_parts)
    except ImportError:
        # Fallback to PyPDF2
        try:
            from PyPDF2 import PdfReader

            reader = PdfReader(file_path)
            return "\n\n".join(
                page.extract_text() or "" for page in reader.pages
            )
        except ImportError:
            logger.error("No PDF library available (pdfplumber or PyPDF2)")
            return ""


def _extract_text_from_docx(file_path: str) -> str:
    """Extract text from a DOCX file."""
    try:
        import docx

        doc = docx.Document(file_path)
        return "\n\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        logger.error("python-docx not installed")
        return ""


def _extract_text(file_path: str) -> str:
    """Extract text from any supported file type."""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return _extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return _extract_text_from_docx(file_path)
    elif ext in (".txt", ".md", ".markdown"):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    else:
        logger.warning(f"Unsupported file extension: {ext}")
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()


# ── Main Processing Task ────────────────────────────────────────


@shared_task(
    bind=True,
    name="app.tasks.document_tasks.process_document_task",
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
)
def process_document_task(self, document_id: str, file_path: str) -> dict[str, Any]:
    """
    Process a document through the full RAG pipeline.

    Steps:
    1. Extract text from file
    2. Build PageIndex tree (reasoning-based)
    3. Chunk → Embed → Qdrant upsert (vector-based)
    4. Update Document.is_processed = True in DB

    Uses sync wrappers around async code since Celery workers are sync.
    """
    import asyncio

    logger.info(f"Processing document {document_id} from {file_path}")

    try:
        # Step 1: Extract text
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        text = _extract_text(file_path)
        if not text.strip():
            raise ValueError("No text extracted from document")

        word_count = len(text.split())
        logger.info(
            f"Document {document_id}: extracted {word_count} words "
            f"({len(text)} chars)"
        )

        # Step 2 & 3: RAG pipeline (async)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                _async_process_document(document_id, text, file_path, word_count)
            )
        finally:
            loop.close()

        logger.info(f"Document {document_id} processed successfully: {result}")
        return result

    except Exception as exc:
        logger.error(f"Document processing failed for {document_id}: {exc}")
        # Mark document as failed in DB
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_mark_document_failed(document_id, str(exc)))
            finally:
                loop.close()
        except Exception:
            pass

        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


async def _async_process_document(
    document_id: str,
    text: str,
    file_path: str,
    word_count: int,
) -> dict[str, Any]:
    """Async portion of document processing."""
    from app.core.database import async_session_factory
    from app.models.models import Document
    from sqlalchemy import select

    # Process through RAG pipeline
    rag_result: dict[str, Any] = {}
    try:
        from app.services.rag_service import get_rag_orchestrator

        orchestrator = get_rag_orchestrator()
        rag_result = await orchestrator.process_document(
            document_id=document_id,
            text=text,
            metadata={
                "file_path": file_path,
                "word_count": word_count,
            },
        )
    except Exception as exc:
        logger.warning(f"RAG processing partial failure: {exc}")
        rag_result = {"status": "partial", "error": str(exc)}

    # Update document status in DB
    async with async_session_factory() as db:
        result = await db.execute(
            select(Document).where(Document.id == uuid.UUID(document_id))
        )
        doc = result.scalar_one_or_none()
        if doc:
            doc.is_processed = True
            doc.metadata_ = {
                **(doc.metadata_ or {}),
                "word_count": word_count,
                "text_length": len(text),
                "rag_result": rag_result,
            }
            await db.commit()

    return {
        "document_id": document_id,
        "word_count": word_count,
        "status": "processed",
        **rag_result,
    }


async def _mark_document_failed(document_id: str, error: str) -> None:
    """Mark a document as failed in the database."""
    from app.core.database import async_session_factory
    from app.models.models import Document
    from sqlalchemy import select

    async with async_session_factory() as db:
        result = await db.execute(
            select(Document).where(Document.id == uuid.UUID(document_id))
        )
        doc = result.scalar_one_or_none()
        if doc:
            doc.metadata_ = {
                **(doc.metadata_ or {}),
                "processing_error": error,
                "status": "failed",
            }
            await db.commit()


# ── Scheduled Tasks ──────────────────────────────────────────────


@shared_task(
    name="app.tasks.document_tasks.reindex_document",
    max_retries=2,
    default_retry_delay=120,
)
def reindex_document(document_id: str) -> dict[str, Any]:
    """Re-process an already uploaded document (e.g., after model upgrade)."""
    import asyncio

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_reindex_async(document_id))
    finally:
        loop.close()


async def _reindex_async(document_id: str) -> dict[str, Any]:
    """Async reindexing logic."""
    from app.core.database import async_session_factory
    from app.models.models import Document
    from sqlalchemy import select

    async with async_session_factory() as db:
        result = await db.execute(
            select(Document).where(Document.id == uuid.UUID(document_id))
        )
        doc = result.scalar_one_or_none()
        if not doc:
            return {"error": "Document not found"}

        if not doc.file_path or not os.path.exists(doc.file_path):
            return {"error": "File not found on disk"}

        text = _extract_text(doc.file_path)
        if not text.strip():
            return {"error": "No text extracted"}

    return await _async_process_document(
        document_id, text, doc.file_path, len(text.split())
    )
