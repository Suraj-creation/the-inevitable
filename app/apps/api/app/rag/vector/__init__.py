"""
Vector Search — Qdrant + FlashRank Reranking
=============================================

Semantic vector search over document chunks using Qdrant.
Results are reranked with FlashRank (cross-encoder) for
higher precision.

Implementation: see services/rag_service.py → VectorSearchService
"""
