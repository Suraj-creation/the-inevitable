"""
PageIndex — Reasoning-Based Tree Retrieval
==========================================

Builds a hierarchical tree index over long documents (50+ pages).
LLM agents traverse the tree, reading summaries at each level to
decide which branches contain the answer. Achieves 98.7% accuracy
on multi-hop reasoning questions.

Implementation: see services/rag_service.py → PageIndexService
"""
