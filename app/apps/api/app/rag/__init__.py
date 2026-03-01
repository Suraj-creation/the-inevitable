"""
The Inevitable — Agentic RAG Package
=====================================

Dual-path hybrid retrieval:
  Path A: PageIndex — reasoning-based tree search
  Path B: Qdrant — vector similarity search + FlashRank reranking

The orchestrator in services/rag_service.py selects strategy per query.
Sub-modules here provide the low-level implementations.
"""
