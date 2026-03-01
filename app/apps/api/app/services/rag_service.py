"""
Agentic RAG Service
====================
The dual-path retrieval system that powers document querying.

Architecture (from tech-stack.md & Core-functionalities.md):
- Path A: PageIndex — reasoning-based tree search for long PDFs/textbooks
  - Builds a hierarchical tree index over document content
  - Uses LLM reasoning to traverse the tree and find relevant sections
  - 98.7% accuracy on long-document QA benchmarks
- Path B: Qdrant — vector search + FlashRank reranking
  - Chunks documents → embeds → stores in Qdrant
  - Retrieves top-k candidates → re-ranks with FlashRank
  - Best for cross-document semantic search
- Orchestrator: Agent decides which path (or hybrid) per query

Processing Pipeline:
  Document upload → Text extraction → Parallel indexing:
    → PageIndex tree construction
    → Chunk + embed + Qdrant upsert

Query Pipeline:
  User query → Strategy selection → Path A / B / hybrid →
  Result fusion → Confidence scoring → Response
"""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class RetrievalStrategy(str, Enum):
    """Available retrieval strategies."""

    AUTO = "auto"
    PAGEINDEX = "pageindex"
    VECTOR = "vector"
    HYBRID = "hybrid"


@dataclass
class RAGResult:
    """A single retrieval result with source and confidence."""

    content: str
    source: str
    page_number: int | None = None
    section: str | None = None
    confidence: float = 0.0
    retrieval_method: str = "auto"
    document_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RAGQueryResult:
    """Complete result from a RAG query."""

    query: str
    results: list[RAGResult]
    strategy_used: RetrievalStrategy
    total_candidates: int = 0
    latency_ms: float = 0.0


def _chunk_text(text: str, chunk_size: int = 512, overlap: int = 64) -> list[str]:
    """Split text into overlapping chunks for vector indexing."""
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        # Try to break at sentence/paragraph boundary
        if end < len(text):
            last_period = chunk.rfind(".")
            last_newline = chunk.rfind("\n")
            break_point = max(last_period, last_newline)
            if break_point > chunk_size // 2:
                chunk = chunk[: break_point + 1]
                end = start + break_point + 1
        chunks.append(chunk.strip())
        start = end - overlap
    return [c for c in chunks if c]


def _build_section_tree(text: str) -> list[dict[str, Any]]:
    """Build a simple hierarchical section tree from text."""
    lines = text.split("\n")
    tree: list[dict[str, Any]] = []
    current_section: dict[str, Any] = {"title": "Introduction", "content": "", "children": []}

    for line in lines:
        stripped = line.strip()
        # Detect headings (markdown-style or all-caps short lines)
        if stripped.startswith("#") or (
            len(stripped) < 100 and stripped.isupper() and len(stripped) > 3
        ):
            if current_section["content"].strip():
                tree.append(current_section)
            title = stripped.lstrip("#").strip()
            current_section = {"title": title, "content": "", "children": []}
        else:
            current_section["content"] += line + "\n"

    if current_section["content"].strip():
        tree.append(current_section)

    return tree


class PageIndexService:
    """
    PageIndex — Reasoning-based tree search for long documents.

    How it works:
    1. Build: Parse document → Build hierarchical tree of section summaries
    2. Query: LLM reasons about which tree branches are relevant
    3. Traverse: Follow promising branches → Extract relevant passages
    4. Score: Confidence scoring based on reasoning chain
    """

    def __init__(self):
        self._indexes: dict[str, dict[str, Any]] = {}

    async def build_index(
        self,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Build a PageIndex tree for a document.

        Steps:
        1. Split document into sections
        2. Generate summary for each section (LLM call)
        3. Build hierarchical tree
        4. Store tree structure for later traversal
        """
        from app.services.llm_service import get_llm_service

        llm = get_llm_service()
        sections = _build_section_tree(text)

        # Generate summaries for each section via LLM
        summarized_nodes: list[dict[str, Any]] = []
        for i, section in enumerate(sections):
            content = section["content"][:2000]  # Cap per-section length
            try:
                resp = await llm.complete(
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a document indexer. Summarize the following section in 1-2 sentences for a search index. Be factual and concise.",
                        },
                        {
                            "role": "user",
                            "content": f"Section: {section['title']}\n\n{content}",
                        },
                    ],
                    task_type="fast",
                    max_tokens=150,
                    temperature=0.1,
                )
                summary = resp.content
            except Exception:
                summary = content[:200]

            summarized_nodes.append(
                {
                    "index": i,
                    "title": section["title"],
                    "summary": summary,
                    "content_hash": hashlib.md5(content.encode()).hexdigest(),
                    "content_length": len(section["content"]),
                    "content": section["content"],
                }
            )

        tree = {
            "document_id": document_id,
            "type": "tree",
            "total_sections": len(summarized_nodes),
            "nodes": summarized_nodes,
            "metadata": metadata or {},
            "status": "indexed",
        }

        self._indexes[document_id] = tree
        logger.info(
            "pageindex_build",
            document_id=document_id,
            sections=len(summarized_nodes),
        )
        return tree

    async def query(
        self,
        document_id: str,
        query: str,
        max_results: int = 5,
    ) -> list[RAGResult]:
        """
        Query a document using reasoning-based tree traversal.

        The LLM evaluates each tree node's summary against the query,
        then selects the most relevant sections.
        """
        tree = self._indexes.get(document_id)
        if not tree or not tree.get("nodes"):
            return []

        from app.services.llm_service import get_llm_service

        llm = get_llm_service()

        # Build a summary of all sections for the LLM to reason about
        section_list = "\n".join(
            f"[{n['index']}] {n['title']}: {n['summary']}"
            for n in tree["nodes"]
        )

        try:
            resp = await llm.complete(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a document retrieval agent. Given a query and section summaries, "
                            "return the indices of the most relevant sections as a comma-separated list "
                            "of numbers. Only return the numbers, nothing else. Example: 0,2,5"
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Query: {query}\n\nSections:\n{section_list}",
                    },
                ],
                task_type="fast",
                max_tokens=50,
                temperature=0.0,
            )

            # Parse selected indices
            selected_indices: list[int] = []
            for part in resp.content.strip().split(","):
                part = part.strip()
                if part.isdigit():
                    idx = int(part)
                    if 0 <= idx < len(tree["nodes"]):
                        selected_indices.append(idx)

            if not selected_indices:
                selected_indices = list(range(min(max_results, len(tree["nodes"]))))

        except Exception as exc:
            logger.warning("pageindex_reasoning_fallback", error=str(exc))
            selected_indices = list(range(min(max_results, len(tree["nodes"]))))

        results: list[RAGResult] = []
        for idx in selected_indices[:max_results]:
            node = tree["nodes"][idx]
            confidence = max(0.5, 1.0 - (idx * 0.1))  # Decay by position
            results.append(
                RAGResult(
                    content=node["content"][:1500],
                    source=f"{document_id}#{node['title']}",
                    section=node["title"],
                    confidence=round(confidence, 2),
                    retrieval_method="pageindex",
                    document_id=document_id,
                    metadata={"summary": node["summary"]},
                )
            )

        logger.info(
            "pageindex_query",
            document_id=document_id,
            query=query[:80],
            results=len(results),
        )
        return results


class VectorSearchService:
    """
    Vector search via Qdrant + FlashRank reranking.

    Pipeline:
    1. Chunk document → Embed chunks → Upsert to Qdrant
    2. Query: Embed query → Search Qdrant → Get top-k candidates
    3. Rerank: FlashRank reranks candidates by relevance
    4. Return scored results
    """

    def __init__(self):
        self._client: Any = None
        self._reranker: Any = None

    async def _ensure_client(self):
        """Lazy-init Qdrant client."""
        if self._client is not None:
            return

        try:
            from qdrant_client import AsyncQdrantClient
            from app.core.config import get_settings

            settings = get_settings()
            self._client = AsyncQdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
            )

            # Ensure collection exists
            from qdrant_client.models import Distance, VectorParams

            collections = await self._client.get_collections()
            collection_names = [c.name for c in collections.collections]

            if "documents" not in collection_names:
                await self._client.create_collection(
                    collection_name="documents",
                    vectors_config=VectorParams(
                        size=768,  # Gemini text-embedding-004 dimension
                        distance=Distance.COSINE,
                    ),
                )
                logger.info("qdrant_collection_created", name="documents")

            logger.info("qdrant_client_initialized")

        except ImportError:
            logger.warning("qdrant_client_not_installed — vector search disabled")
        except Exception as exc:
            logger.warning("qdrant_init_error", error=str(exc))

    def _ensure_reranker(self):
        """Lazy-init FlashRank reranker."""
        if self._reranker is not None:
            return

        try:
            from flashrank import Ranker

            self._reranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")
            logger.info("flashrank_reranker_initialized")
        except ImportError:
            logger.warning("flashrank_not_installed — reranking disabled")
        except Exception as exc:
            logger.warning("flashrank_init_error", error=str(exc))

    async def index_document(
        self,
        document_id: str,
        chunks: list[str],
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
    ) -> int:
        """Index document chunks in Qdrant. Returns upserted count."""
        await self._ensure_client()

        if not self._client:
            logger.warning("qdrant_not_available — skipping indexing")
            return 0

        try:
            from qdrant_client.models import PointStruct

            points = [
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=emb,
                    payload={
                        "document_id": document_id,
                        "chunk_index": i,
                        "content": chunks[i],
                        **(metadata[i] if metadata and i < len(metadata) else {}),
                    },
                )
                for i, emb in enumerate(embeddings)
            ]

            await self._client.upsert(
                collection_name="documents",
                points=points,
            )

            logger.info(
                "qdrant_indexed",
                document_id=document_id,
                chunks=len(chunks),
            )
            return len(chunks)

        except Exception as exc:
            logger.error("qdrant_index_error", error=str(exc))
            return 0

    async def search(
        self,
        query_embedding: list[float],
        document_ids: list[str] | None = None,
        top_k: int = 10,
    ) -> list[RAGResult]:
        """Search Qdrant for relevant chunks. Optionally filter by document IDs."""
        await self._ensure_client()

        if not self._client:
            return []

        try:
            from qdrant_client.models import Filter, FieldCondition, MatchAny

            filter_ = None
            if document_ids:
                filter_ = Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchAny(any=document_ids),
                        )
                    ]
                )

            search_results = await self._client.search(
                collection_name="documents",
                query_vector=query_embedding,
                query_filter=filter_,
                limit=top_k,
            )

            results: list[RAGResult] = []
            for hit in search_results:
                payload = hit.payload or {}
                results.append(
                    RAGResult(
                        content=payload.get("content", ""),
                        source=payload.get("document_id", "unknown"),
                        confidence=round(float(hit.score), 3),
                        retrieval_method="vector",
                        document_id=payload.get("document_id"),
                        metadata={
                            "chunk_index": payload.get("chunk_index"),
                            "score": hit.score,
                        },
                    )
                )

            logger.info("qdrant_search", results=len(results), top_k=top_k)
            return results

        except Exception as exc:
            logger.error("qdrant_search_error", error=str(exc))
            return []

    async def rerank(
        self,
        query: str,
        results: list[RAGResult],
        top_k: int = 5,
    ) -> list[RAGResult]:
        """Rerank results using FlashRank cross-encoder."""
        if not results:
            return results

        self._ensure_reranker()

        if not self._reranker:
            return results[:top_k]

        try:
            from flashrank import RerankRequest

            passages = [
                {"id": str(i), "text": r.content, "meta": {"source": r.source}}
                for i, r in enumerate(results)
            ]

            rerank_request = RerankRequest(query=query, passages=passages)
            reranked = self._reranker.rerank(rerank_request)

            reranked_results: list[RAGResult] = []
            for item in reranked[:top_k]:
                idx = int(item["id"])
                original = results[idx]
                original.confidence = round(float(item["score"]), 3)
                reranked_results.append(original)

            logger.info("flashrank_reranked", count=len(reranked_results))
            return reranked_results

        except Exception as exc:
            logger.warning("rerank_fallback", error=str(exc))
            return results[:top_k]

    async def delete_document(self, document_id: str) -> None:
        """Remove all vectors for a document from Qdrant."""
        await self._ensure_client()

        if not self._client:
            return

        try:
            from qdrant_client.models import Filter, FieldCondition, MatchValue

            await self._client.delete(
                collection_name="documents",
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id),
                        )
                    ]
                ),
            )
            logger.info("qdrant_deleted", document_id=document_id)

        except Exception as exc:
            logger.error("qdrant_delete_error", error=str(exc))


class AgenticRAGOrchestrator:
    """
    The intelligent RAG orchestrator that decides retrieval strategy per query.

    Decision Logic:
    - Single document + long doc → PageIndex (reasoning-based)
    - Multiple documents / cross-reference → Vector search
    - Complex query → Hybrid (both, then fusion)
    - User override → Respect explicit strategy choice
    """

    def __init__(self):
        self.pageindex = PageIndexService()
        self.vector_search = VectorSearchService()

    async def _select_strategy(
        self,
        query: str,
        document_ids: list[str] | None,
        explicit_strategy: RetrievalStrategy | None,
    ) -> RetrievalStrategy:
        """Select the optimal retrieval strategy for this query."""
        if explicit_strategy and explicit_strategy != RetrievalStrategy.AUTO:
            return explicit_strategy

        # Heuristic strategy selection
        if document_ids and len(document_ids) == 1:
            return RetrievalStrategy.PAGEINDEX
        elif document_ids and len(document_ids) > 3:
            return RetrievalStrategy.VECTOR
        else:
            return RetrievalStrategy.HYBRID

    async def query(
        self,
        query: str,
        user_id: uuid.UUID,
        document_ids: list[uuid.UUID] | None = None,
        max_results: int = 5,
        strategy: RetrievalStrategy = RetrievalStrategy.AUTO,
    ) -> RAGQueryResult:
        """
        Execute an Agentic RAG query across the user's document corpus.
        Returns fused, scored, and ranked results.
        """
        import time

        start = time.monotonic()
        doc_id_strs = [str(d) for d in document_ids] if document_ids else None
        selected = await self._select_strategy(query, doc_id_strs, strategy)

        results: list[RAGResult] = []

        if selected in (RetrievalStrategy.PAGEINDEX, RetrievalStrategy.HYBRID):
            for doc_id in (doc_id_strs or []):
                pi_results = await self.pageindex.query(doc_id, query, max_results)
                results.extend(pi_results)

        if selected in (RetrievalStrategy.VECTOR, RetrievalStrategy.HYBRID):
            # Embed query and search
            from app.services.llm_service import get_llm_service

            try:
                embeddings = await get_llm_service().embed([query])
                query_vector = embeddings[0]
            except Exception:
                query_vector = [0.0] * 768

            v_results = await self.vector_search.search(
                query_vector, doc_id_strs, max_results
            )
            results.extend(v_results)

        # Rerank all results via FlashRank
        if len(results) > max_results:
            results = await self.vector_search.rerank(query, results, max_results)
        else:
            results.sort(key=lambda r: r.confidence, reverse=True)

        latency = (time.monotonic() - start) * 1000

        logger.info(
            "rag_query",
            strategy=selected.value,
            result_count=len(results),
            latency_ms=round(latency, 1),
        )

        return RAGQueryResult(
            query=query,
            results=results,
            strategy_used=selected,
            total_candidates=len(results),
            latency_ms=latency,
        )

    async def process_document(
        self,
        document_id: str,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Process a document for both retrieval paths (parallel).

        1. Build PageIndex tree (reasoning-based)
        2. Chunk → Embed → Qdrant upsert (vector-based)
        """
        from app.services.llm_service import get_llm_service

        # Run both indexing paths
        tree_task = asyncio.create_task(
            self.pageindex.build_index(document_id, text, metadata)
        )

        # Chunk and embed for vector index
        chunks = _chunk_text(text)
        try:
            embeddings = await get_llm_service().embed(chunks)
        except Exception as exc:
            logger.warning("embed_error_during_processing", error=str(exc))
            embeddings = [[0.0] * 768 for _ in chunks]

        vector_task = asyncio.create_task(
            self.vector_search.index_document(
                document_id,
                chunks,
                embeddings,
                [{"chunk_index": i} for i in range(len(chunks))],
            )
        )

        tree_index, vector_count = await asyncio.gather(tree_task, vector_task)

        logger.info(
            "rag_process_document",
            document_id=document_id,
            text_length=len(text),
            sections=tree_index.get("total_sections", 0),
            vectors=vector_count,
        )

        return {
            "tree_index": tree_index,
            "vector_count": vector_count,
            "chunk_count": len(chunks),
            "status": "processed",
        }


# Module-level singleton
_rag_orchestrator: AgenticRAGOrchestrator | None = None


def get_rag_orchestrator() -> AgenticRAGOrchestrator:
    """Get the global Agentic RAG orchestrator."""
    global _rag_orchestrator
    if _rag_orchestrator is None:
        _rag_orchestrator = AgenticRAGOrchestrator()
    return _rag_orchestrator
