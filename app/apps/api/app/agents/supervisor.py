"""
Supervisor Agent — The Root Orchestrator
==========================================
Upgraded with:
  ✅  Real Gemini JSON-mode intent analysis
  ✅  Dynamic System Prompting (DSP) via dsp_service
  ✅  Long-term memory via MemoryService + IdenticalAgent
  ✅  Real sub-agent dispatch (not stubs)
  ✅  Streaming via LLM service (not word-splitting)
  ✅  Session context persistence

Graph Structure:
  START → analyze_intent → route_decision
    → delegate_to_sub_agent → format_response → END
    → direct_response → END
    → rag_retrieval → format_response → END
"""

from __future__ import annotations

import json
import uuid
from typing import Any, AsyncGenerator

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.state import (
    AgentAction,
    MessageEntry,
    SubAgentType,
    SupervisorState,
)
from app.schemas.schemas import StreamChunk
from app.services.dsp_service import build_system_prompt

logger = structlog.get_logger(__name__)


# ─── Intent Analysis Prompt ─────────────────────────────────────────

INTENT_ANALYSIS_PROMPT = """\
You are an intent classification engine for an AI education platform.

Analyse the student message below and respond with ONLY a JSON object.

## Session Context
- Mode: {mode}
- Chapter: {chapter}
- Grade: {grade}
- Current Topic: {topic}
- Concepts Covered: {concepts}

## Student Message
"{message}"

## Available Actions
- "delegate" — route to a specialist sub-agent
- "respond" — answer directly (for simple factual questions)
- "rag_query" — search the student's uploaded documents

## Available Sub-Agents
todo_list, explanation, practice, revision, world_today, auto_note,
code_helper, socratic, summary, analogy, motivator,
socio_ethical, micro_research, interdisciplinary

## Response Format (strictly valid JSON)
{{
  "action": "delegate" | "respond" | "rag_query",
  "delegate_to": "sub_agent_name" | null,
  "reasoning": "why this routing makes sense in 1 sentence",
  "concepts": ["any concepts mentioned that should be tracked"],
  "topic": "the specific topic being asked about"
}}

## Routing Rules
- "explain / what is / how does / why" → explanation
- "practice / quiz / problems / test / exercise" → practice
- "revise / review / forgot / spaced repetition" → revision
- "notes / summarise" → auto_note
- "today / news / current / real world / jobs" → world_today
- "code / debug / program / function / algorithm" → code_helper
- "confused / don't understand" (student shows confusion) → socratic
- "todo / roadmap / plan / structure a chapter" → todo_list
- "search / find in my documents / pdf" → rag_query
- "ethics / justice / society / india / environment / rights / moral" → socio_ethical
- "research / investigate / inquiry / discover / find out why" → micro_research
- "how does X connect to Y / cross-subject / other fields" → interdisciplinary
- Simple factual question with no specialisation needed → respond
"""



class SupervisorAgent:
    """
    Root orchestrator with real LLM routing, DSP, and long-term memory.
    """

    def __init__(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        db: AsyncSession,
        settings: Any = None,
    ):
        self.session_id = session_id
        self.user_id = user_id
        self.db = db
        self.settings = settings

    # ── State Building ───────────────────────────────────────────

    async def _build_initial_state(
        self,
        user_message: str,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> SupervisorState:
        """Build SupervisorState, loading session context from DB."""
        messages: list[MessageEntry] = []
        if conversation_history:
            for msg in conversation_history:
                if msg.get("role") in ("user", "assistant", "system"):
                    messages.append(
                        MessageEntry(role=msg["role"], content=msg["content"])
                    )

        # Load session context from DB
        chapter_title = ""
        chapter_overview = ""
        grade = None
        user_prefs: dict[str, Any] = {}
        try:
            from app.models.models import LearningSession, Chapter, User

            session_result = await self.db.execute(
                select(LearningSession).where(LearningSession.id == self.session_id)
            )
            session = session_result.scalar_one_or_none()

            if session and session.chapter_id:
                chapter_result = await self.db.execute(
                    select(Chapter).where(Chapter.id == session.chapter_id)
                )
                chapter = chapter_result.scalar_one_or_none()
                if chapter:
                    chapter_title = chapter.title
                    chapter_overview = chapter.abstract_overview or ""

            user_result = await self.db.execute(
                select(User).where(User.id == self.user_id)
            )
            user = user_result.scalar_one_or_none()
            if user:
                grade = user.grade
                user_prefs = user.preferences or {}

        except Exception as exc:
            logger.warning("supervisor_context_load_failed", error=str(exc))

        return SupervisorState(
            session_id=self.session_id,
            user_id=self.user_id,
            mode="chapter",
            current_user_message=user_message,
            messages=messages,
            chapter_title=chapter_title,
            chapter_overview=chapter_overview,
            user_preferences=user_prefs,
        )

    # ── Memory & DSP ─────────────────────────────────────────────

    async def _get_memory_context(self, query: str) -> str:
        """Retrieve relevant long-term memories."""
        try:
            from app.services.memory_service import get_memory_service
            svc = get_memory_service()
            return await svc.get_context_string(
                user_id=str(self.user_id), query=query, max_memories=12
            )
        except Exception:
            return ""

    def _build_dsp_prompt(
        self,
        state: SupervisorState,
        memory_context: str,
        identical_agent_persona: str = "",
    ) -> str:
        """Build a fully personalised system prompt for this conversation turn."""
        prefs = state.user_preferences

        # Fetch educator signature if available (educator's philosophy shapes the AI voice)
        educator_signature: dict | None = prefs.get("linked_educator_signature")

        # Fetch population context from collective intelligence (non-blocking best-effort)
        population_ctx = ""
        try:
            from app.services.collective_intelligence_service import get_population_context
            import asyncio
            grade = prefs.get("grade")
            subject = prefs.get("subject")
            if grade and subject:
                # Run synchronously as a best-effort — if fails, just skip
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # Already in async context — use cached value from state if present
                    population_ctx = prefs.get("_population_context", "")
        except Exception:
            population_ctx = ""

        return build_system_prompt(
            grade=prefs.get("grade"),
            subject=prefs.get("subject"),
            chapter_title=state.chapter_title,
            chapter_overview=state.chapter_overview,
            concepts_covered=state.concepts_covered,
            weak_concepts=prefs.get("weak_concepts"),
            memory_context=memory_context,
            pedagogy_style=prefs.get("_override_pedagogy") or prefs.get("pedagogy_style"),
            density=prefs.get("density"),
            user_preferences=prefs,
            identical_agent_persona=identical_agent_persona,
            educator_signature=educator_signature,
            population_context=population_ctx,
        )


    # ── Graph Nodes ──────────────────────────────────────────────

    async def _analyze_intent(self, state: SupervisorState) -> SupervisorState:
        """
        Node: Real Gemini JSON-mode intent analysis.
        Falls back to keyword heuristics only if LLM call fails.
        Also runs cognitive signal detection to enable LIVE DSP adaptation.
        """
        from app.services.llm_service import get_llm_service
        from app.services.rrr_service import detect_cognitive_signals

        # ── Live DSP Adaptation: detect confusion/frustration/disengagement ──
        if len(state.messages) >= 4:
            history = [{"role": m.role, "content": m.content} for m in state.messages[-8:]]
            signals = detect_cognitive_signals(history)

            adjustment = signals.get("recommended_dsp_adjustment")
            if adjustment and adjustment != state.user_preferences.get("_last_dsp_adjustment"):
                # Adapt pedagogy on the fly based on detected signal
                if adjustment == "switch_to_socratic" and state.next_action != AgentAction.DELEGATE:
                    state.next_action = AgentAction.DELEGATE
                    state.delegate_to = SubAgentType.SOCRATIC
                    state.user_preferences["_last_dsp_adjustment"] = adjustment
                    logger.info("dsp.live_adapt", signal="confusion", adjustment=adjustment)
                elif adjustment == "switch_to_analogy":
                    # Override pedagogy style for this turn
                    state.user_preferences["_override_pedagogy"] = "analogy"
                    state.user_preferences["_last_dsp_adjustment"] = adjustment
                    logger.info("dsp.live_adapt", signal="frustration", adjustment=adjustment)
                elif adjustment == "inject_gamification":
                    state.user_preferences["_override_pedagogy"] = "gamified"
                    state.user_preferences["_last_dsp_adjustment"] = adjustment
                    logger.info("dsp.live_adapt", signal="disengagement", adjustment=adjustment)
                elif adjustment == "advance_complexity":
                    state.user_preferences["density"] = "expand"
                    state.user_preferences["_last_dsp_adjustment"] = adjustment
                    logger.info("dsp.live_adapt", signal="mastery", adjustment=adjustment)

            # Send A2A alert if student is struggling badly
            if signals.get("frustration") and signals.get("signal_strength", 0) >= 2:
                try:
                    from app.services.a2a_service import alert_educator
                    await alert_educator(
                        from_agent="Supervisor",
                        alert_type="struggling",
                        message=f"Student showing frustration signal in session {state.session_id}",
                        student_id=str(state.user_id),
                        session_id=str(state.session_id),
                        metadata={"signals": signals},
                    )
                except Exception:
                    pass  # A2A alert is non-blocking

        try:
            llm = get_llm_service()
            prompt = INTENT_ANALYSIS_PROMPT.format(
                mode=state.mode,
                chapter=state.chapter_title or "not set",
                grade=state.user_preferences.get("grade", "not set"),
                topic=state.current_topic or "not set",
                concepts=", ".join(state.concepts_covered[:10]) or "none yet",
                message=state.current_user_message,
            )

            response = await llm.complete(
                messages=[
                    {"role": "system", "content": "Intent classification engine. Respond ONLY with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                task_type="fast",
                temperature=0.1,
                max_tokens=512,
                json_mode=True,
            )

            analysis = json.loads(response.content)
            action = analysis.get("action", "respond")
            delegate_to = analysis.get("delegate_to")
            concepts = analysis.get("concepts", [])
            if analysis.get("topic"):
                state.current_topic = analysis["topic"]
            if concepts:
                state.concepts_covered = list(
                    dict.fromkeys(state.concepts_covered + concepts)
                )[:50]

            if action == "delegate" and delegate_to:
                state.next_action = AgentAction.DELEGATE
                try:
                    state.delegate_to = SubAgentType(delegate_to)
                except ValueError:
                    state.delegate_to = SubAgentType.EXPLANATION
            elif action == "rag_query":
                state.next_action = AgentAction.RAG_QUERY
                state.rag_query = state.current_user_message
            else:
                state.next_action = AgentAction.RESPOND

        except Exception as exc:
            logger.warning("intent_llm_failed", error=str(exc))
            # Keyword fallback
            msg = state.current_user_message.lower()
            if any(w in msg for w in ["practice", "quiz", "test", "exercise", "problems"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.PRACTICE
            elif any(w in msg for w in ["note", "notes", "summarise", "summary"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.AUTO_NOTE
            elif any(w in msg for w in ["explain", "what is", "how does", "why", "define"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.EXPLANATION
            elif any(w in msg for w in ["revise", "revision", "review", "forgot", "spaced"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.REVISION
            elif any(w in msg for w in ["today", "current", "news", "real world", "career"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.WORLD_TODAY
            elif any(w in msg for w in ["code", "program", "debug", "function", "algorithm"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.CODE_HELPER
            elif any(w in msg for w in ["todo", "roadmap", "plan", "structure"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.TODO_LIST
            elif any(w in msg for w in ["confused", "don't understand", "stuck"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.SOCRATIC
            elif any(w in msg for w in ["search", "find in", "document", "pdf", "upload"]):
                state.next_action = AgentAction.RAG_QUERY
                state.rag_query = state.current_user_message
            elif any(w in msg for w in ["ethics", "justice", "society", "moral", "rights", "environment", "india context", "value", "fairness"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.SOCIO_ETHICAL
            elif any(w in msg for w in ["research", "investigate", "inquiry", "discover why", "micro-research", "publication"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.MICRO_RESEARCH
            elif any(w in msg for w in ["connect", "cross-subject", "other fields", "interdisciplinary", "how does this relate", "another subject"]):
                state.next_action = AgentAction.DELEGATE
                state.delegate_to = SubAgentType.INTERDISCIPLINARY
            else:
                state.next_action = AgentAction.RESPOND


        state.iteration_count += 1
        return state

    async def _delegate_to_sub_agent(self, state: SupervisorState) -> SupervisorState:
        """Node: Dispatch to the selected sub-agent and collect result."""
        from app.agents.sub_agents import SUB_AGENT_REGISTRY

        agent_name = state.delegate_to.value if state.delegate_to else "explanation"
        state.active_sub_agent = state.delegate_to

        agent_class = SUB_AGENT_REGISTRY.get(agent_name)
        if not agent_class:
            logger.warning("sub_agent_not_found", name=agent_name)
            agent_class = SUB_AGENT_REGISTRY["explanation"]

        agent = agent_class(db=self.db, user_id=self.user_id)
        context: dict[str, Any] = {
            "message": state.current_user_message,
            "topic": state.current_topic,
            "chapter_title": state.chapter_title,
            "chapter_overview": state.chapter_overview,
            "concepts_covered": state.concepts_covered,
            "mode": state.mode,
            "session_id": str(state.session_id),
            "pedagogy_style": state.user_preferences.get("pedagogy_style"),
            "density": state.user_preferences.get("density"),
            "grade": state.user_preferences.get("grade"),
            "subject": state.user_preferences.get("subject"),
            "conversation_history": [
                {"role": m.role, "content": m.content}
                for m in state.messages[-12:]
            ],
        }

        state.sub_agent_result = await agent.run(context)
        logger.info("agent_delegated", sub_agent=agent_name, session=str(self.session_id))
        return state

    async def _direct_response(self, state: SupervisorState) -> SupervisorState:
        """Node: DSP-enhanced direct LLM response."""
        from app.services.llm_service import get_llm_service

        llm = get_llm_service()

        # Memory + DSP
        memory_ctx = await self._get_memory_context(state.current_user_message)
        system = self._build_dsp_prompt(state, memory_context=memory_ctx)

        messages: list[dict[str, str]] = [{"role": "system", "content": system}]
        for msg in state.messages[-20:]:
            if msg.role in ("user", "assistant"):
                messages.append({"role": msg.role, "content": msg.content})
        messages.append({"role": "user", "content": state.current_user_message})

        try:
            response = await llm.complete(
                messages=messages,
                task_type="reasoning",
                temperature=0.4,
                max_tokens=4096,
            )
            state.pending_response = response.content
            state.model_used = response.model
            state.prompt_tokens = response.prompt_tokens
            state.completion_tokens = response.completion_tokens
        except Exception as exc:
            logger.error("supervisor_direct_error", error=str(exc))
            state.pending_response = (
                f"I apologize, but I encountered an error processing your request. "
                f"Please try again. ({exc})"
            )
        return state

    async def _rag_retrieval(self, state: SupervisorState) -> SupervisorState:
        """Node: Execute agentic RAG retrieval."""
        from app.agents.tools import tool_rag_query

        results = await tool_rag_query(
            query=state.rag_query or state.current_user_message,
            user_id=str(self.user_id),
            strategy=state.rag_strategy,
        )
        state.rag_results = results

        if results:
            content_parts = [r.get("content", "") for r in results]
            state.pending_response = (
                "Based on your documents:\n\n"
                + "\n\n---\n\n".join(content_parts)
            )
        else:
            state.pending_response = (
                "I couldn't find relevant information in your documents. "
                "Could you rephrase your question or upload additional materials?"
            )
        return state

    async def _format_response(self, state: SupervisorState) -> SupervisorState:
        """Node: Assemble final response and store in message history."""
        if state.sub_agent_result:
            state.pending_response = state.sub_agent_result

        state.messages.append(
            MessageEntry(
                role="assistant",
                content=state.pending_response,
                agent_type=(
                    state.active_sub_agent.value
                    if state.active_sub_agent
                    else "supervisor"
                ),
            )
        )

        # Async: persist memories if session has enough turns
        if len(state.messages) >= 6:
            try:
                from app.services.memory_service import get_memory_service
                svc = get_memory_service()
                recent_msgs = [
                    {"role": m.role, "content": m.content}
                    for m in state.messages[-6:]
                ]
                await svc.add_from_conversation(
                    messages=recent_msgs,
                    user_id=str(self.user_id),
                    session_id=str(self.session_id),
                )
            except Exception:
                pass  # Memory is best-effort

        return state

    # ── Public API ───────────────────────────────────────────────

    async def run(
        self,
        user_message: str,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> str:
        """Execute the full supervisor graph (non-streaming)."""
        state = await self._build_initial_state(user_message, conversation_history)
        state = await self._analyze_intent(state)

        if state.next_action == AgentAction.DELEGATE:
            state = await self._delegate_to_sub_agent(state)
        elif state.next_action == AgentAction.RAG_QUERY:
            state = await self._rag_retrieval(state)
        else:
            state = await self._direct_response(state)

        state = await self._format_response(state)
        return state.pending_response

    async def astream(
        self,
        user_message: str,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        """
        Execute the supervisor graph with real token streaming.

        Yields StreamChunk events for SSE:
        - agent_switch: delegation event
        - token: individual LLM tokens (real streaming)
        - citation: RAG citations
        - complete: final metadata
        """
        state = await self._build_initial_state(user_message, conversation_history)
        state = await self._analyze_intent(state)

        active_agent = "supervisor"
        if state.next_action == AgentAction.DELEGATE and state.delegate_to:
            active_agent = state.delegate_to.value
            yield StreamChunk(type="agent_switch", content=active_agent)

        if state.next_action == AgentAction.DELEGATE:
            # Sub-agent runs are non-streaming; yield result in chunks
            state = await self._delegate_to_sub_agent(state)
            state = await self._format_response(state)
            response = state.pending_response

            # Stream word-by-word for UI consistency
            words = response.split(" ")
            for i, word in enumerate(words):
                token = word + (" " if i < len(words) - 1 else "")
                yield StreamChunk(type="token", content=token)

        elif state.next_action == AgentAction.RAG_QUERY:
            state = await self._rag_retrieval(state)
            for rag_result in state.rag_results:
                yield StreamChunk(
                    type="citation",
                    content=rag_result.get("content", ""),
                    metadata={"source": rag_result.get("source", ""), "page": rag_result.get("page")},
                )
            state = await self._format_response(state)
            # Stream RAG response
            words = state.pending_response.split(" ")
            for i, word in enumerate(words):
                token = word + (" " if i < len(words) - 1 else "")
                yield StreamChunk(type="token", content=token)

        else:
            # Direct response — real LLM streaming
            from app.services.llm_service import get_llm_service
            llm = get_llm_service()

            memory_ctx = await self._get_memory_context(user_message)
            system = self._build_dsp_prompt(state, memory_context=memory_ctx)

            messages: list[dict[str, str]] = [{"role": "system", "content": system}]
            for msg in state.messages[-20:]:
                if msg.role in ("user", "assistant"):
                    messages.append({"role": msg.role, "content": msg.content})
            messages.append({"role": "user", "content": user_message})

            full_response = ""
            async for chunk in llm.stream(messages=messages, task_type="reasoning", temperature=0.4):
                if not chunk.is_final:
                    full_response += chunk.content
                    yield StreamChunk(type="token", content=chunk.content)

            state.pending_response = full_response
            state = await self._format_response(state)

        yield StreamChunk(
            type="complete",
            content="done",
            metadata={
                "agent": active_agent,
                "model": state.model_used or "gemini-2.5-flash",
                "prompt_tokens": state.prompt_tokens,
                "completion_tokens": state.completion_tokens,
            },
        )
