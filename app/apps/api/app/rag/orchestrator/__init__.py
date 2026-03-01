"""
Agentic RAG Orchestrator
========================

Selects between PageIndex and Vector search strategies based on
query characteristics. Can run both in parallel (hybrid mode) and
merge results by confidence.

Implementation: see services/rag_service.py → AgenticRAGOrchestrator
"""
