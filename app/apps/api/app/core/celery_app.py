"""
Celery Application
==================
Async task queue for The Inevitable backend.
Handles background tasks: embeddings, document processing, AI workflows.
"""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "the_inevitable",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.document_tasks",
        "app.tasks.progress_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "scan-due-reviews-daily": {
            "task": "app.tasks.progress_tasks.scan_due_reviews",
            "schedule": 86400.0,  # Every 24 hours
        },
        "compute-aggregate-metrics": {
            "task": "app.tasks.progress_tasks.compute_aggregate_metrics",
            "schedule": 21600.0,  # Every 6 hours
        },
        "cleanup-stale-sessions": {
            "task": "app.tasks.progress_tasks.cleanup_stale_sessions",
            "schedule": 43200.0,  # Every 12 hours
        },
    },
)

# Allow Celery to be referenced as `app.core.celery_app:celery_app`
app = celery_app
