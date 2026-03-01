"""
Agent State Definitions
========================
Typed state schemas for LangGraph agent state machines.

Each agent has a typed state that flows through the graph nodes.
The state captures everything needed for agent decision-making:
- Conversation history
- Current context (chapter, todo items, etc.)
- Active sub-agent information
- Memory references (Mem0)
- Tool results
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentAction(str, Enum):
    """Actions the Supervisor Agent can take."""

    DELEGATE = "delegate"        # Delegate to a sub-agent
    RESPOND = "respond"          # Respond directly
    USE_TOOL = "use_tool"        # Invoke an MCP tool
    RAG_QUERY = "rag_query"      # Query the Agentic RAG pipeline
    END_SESSION = "end_session"  # End the learning session


class SubAgentType(str, Enum):
    """Available sub-agents for delegation."""

    TODO_LIST = "todo_list"
    AUTO_NOTE = "auto_note"
    PRACTICE = "practice"
    REVISION = "revision"
    WORLD_TODAY = "world_today"
    RESEARCH = "research"
    EXPLANATION = "explanation"
    VISUALIZATION = "visualization"
    CODE_HELPER = "code_helper"
    SOCRATIC = "socratic"
    SUMMARY = "summary"
    QUIZ = "quiz"
    ANALOGY = "analogy"
    MOTIVATOR = "motivator"
    # P3 value & research agents
    SOCIO_ETHICAL = "socio_ethical"
    MICRO_RESEARCH = "micro_research"
    INTERDISCIPLINARY = "interdisciplinary"



class MessageEntry(BaseModel):
    """A single message in the conversation."""

    role: Literal["user", "assistant", "system", "tool"]
    content: str
    agent_type: str | None = None
    citations: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    """A tool invocation request via MCP."""

    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: str | None = None


class SupervisorState(BaseModel):
    """
    Root state for the Supervisor Agent (LangGraph state machine).

    This is the central state that flows through all graph nodes.
    The Supervisor orchestrates sub-agents and manages the overall
    learning session flow.
    """

    # === Session Context ===
    session_id: uuid.UUID
    user_id: uuid.UUID
    mode: str  # "chapter" or "learn"
    chapter_id: uuid.UUID | None = None
    chapter_title: str = ""
    chapter_overview: str = ""

    # === Conversation ===
    messages: list[MessageEntry] = Field(default_factory=list)
    current_user_message: str = ""
    pending_response: str = ""

    # === Agent Routing ===
    next_action: AgentAction = AgentAction.RESPOND
    delegate_to: SubAgentType | None = None
    active_sub_agent: SubAgentType | None = None
    sub_agent_result: str = ""

    # === Learning State ===
    todo_items: list[dict[str, Any]] = Field(default_factory=list)
    current_todo_index: int = 0
    concepts_covered: list[str] = Field(default_factory=list)
    current_topic: str = ""

    # === RAG State ===
    rag_query: str = ""
    rag_results: list[dict[str, Any]] = Field(default_factory=list)
    rag_strategy: str = "auto"

    # === Tool State ===
    tool_calls: list[ToolCall] = Field(default_factory=list)

    # === Memory ===
    user_preferences: dict[str, Any] = Field(default_factory=dict)
    learning_style: str = ""
    memory_context: str = ""  # Retrieved from Mem0

    # === Metadata ===
    model_used: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    iteration_count: int = 0
    max_iterations: int = 10  # Safety limit

    class Config:
        arbitrary_types_allowed = True


class TodoAgentState(BaseModel):
    """State for the To-Do List Agent."""

    chapter_id: uuid.UUID
    chapter_title: str
    chapter_content: str = ""
    document_context: str = ""  # RAG-retrieved content
    generated_todos: list[dict[str, Any]] = Field(default_factory=list)
    abstract_overview: str = ""
    grade_level: int | None = None
    subject: str = ""


class NoteAgentState(BaseModel):
    """State for the Auto Note Builder Agent."""

    session_id: uuid.UUID
    conversation: list[MessageEntry] = Field(default_factory=list)
    note_type: str = "detailed"  # "short" or "detailed"
    generated_content: str = ""
    title: str = ""
    tags: list[str] = Field(default_factory=list)
    subject: str = ""


class PracticeAgentState(BaseModel):
    """State for the Practice Mode Agent."""

    user_id: uuid.UUID
    subject: str = ""
    concepts: list[str] = Field(default_factory=list)
    difficulty_level: int = 3
    mastery_levels: dict[str, float] = Field(default_factory=dict)
    generated_problems: list[dict[str, Any]] = Field(default_factory=list)
    bloom_level: str = "understand"  # Bloom's taxonomy target


class RevisionAgentState(BaseModel):
    """State for the Revision Agent."""

    user_id: uuid.UUID
    due_concepts: list[dict[str, Any]] = Field(default_factory=list)
    weak_concepts: list[dict[str, Any]] = Field(default_factory=list)
    review_plan: list[dict[str, Any]] = Field(default_factory=list)
    spaced_repetition_data: dict[str, Any] = Field(default_factory=dict)
