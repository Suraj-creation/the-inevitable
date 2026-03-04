"""
Celery Tasks Package
====================
Background tasks for The Inevitable.

Modules:
- document_tasks: Document processing pipeline (text extraction → RAG indexing)
- progress_tasks: Spaced repetition scheduling, aggregate metrics, session cleanup
"""

from app.tasks.document_tasks import process_document_task, reindex_document
from app.tasks.progress_tasks import (
    cleanup_stale_sessions,
    compute_aggregate_metrics,
    scan_due_reviews,
)

__all__ = [
    "process_document_task",
    "reindex_document",
    "scan_due_reviews",
    "compute_aggregate_metrics",
    "cleanup_stale_sessions",
]
