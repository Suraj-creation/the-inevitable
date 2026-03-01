"""
P3 Vision Features Routes
===========================
Consolidated API routes for all P3 feature implementations.

Endpoints:
──────────────────────────────────────────────────────
SOCIO-ETHICAL AGENT (Core-functionalities §VII.1)
  POST /socio-ethical/overlay          — ethical overlay for any concept
  POST /socio-ethical/scenario         — civic scenario-based learning
  POST /socio-ethical/great-lives      — historical figure ethical lesson

MICRO-RESEARCH PIPELINE (Core-functionalities §VII.2)
  POST /research/spark                 — turn concept into research question
  POST /research/literature-guide      — literature review roadmap
  POST /research/design                — research methodology design
  POST /research/abstract              — write publication-ready abstract

INTERDISCIPLINARY CONNECTIONS (Core-functionalities §V.3)
  POST /interdisciplinary/web          — build knowledge web for any concept
  POST /interdisciplinary/bridge       — connect two concepts across subjects
  POST /interdisciplinary/global-wisdom — global knowledge traditions view

LANGUAGE LEARNING (Core-functionalities §XXXIII)
  POST /language/vocabulary            — contextual vocabulary session
  POST /language/sentences             — sentence framing lesson
  POST /language/story                 — immersive story-based learning
  POST /language/conversation          — live conversational practice
  GET  /language/pronunciation         — pronunciation guidance

DEEP WORK TRAINING (Core-functionalities §XXXVI)
  POST /deep-work/protocol             — create personalised protocol
  POST /deep-work/session/log          — log a deep work session
  GET  /deep-work/flow-protocol        — flow state entry protocol

SELF-UNDERSTANDING MODULE (Core-functionalities §XXXVII)
  POST /self/discover                  — guided self-discovery session
  POST /self/reflect                   — reflection journal analysis
  POST /self/yoga-session              — personalised yoga/meditation

SPEECH COMPANION (Core-functionalities §XLV)
  POST /speech/prepare                 — comprehensive speech preparation
  POST /speech/assist                  — real-time speech assistance
  POST /speech/meeting-summary         — post-meeting extraction

GLOBAL EDUCATION (Core-functionalities §XXXIV)
  GET  /global-edu/compare             — compare education systems
  GET  /global-edu/wisdom-tradition    — wisdom tradition curriculum
  GET  /global-edu/benchmark           — global benchmark for subject/grade
──────────────────────────────────────────────────────
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.security import get_current_user

# ── Socio-Ethical Agent ─────────────────────────────────────
from app.agents.socio_ethical_agent import SocioEthicalAgent

# ── Micro-Research Agent ────────────────────────────────────
from app.agents.micro_research_agent import MicroResearchAgent

# ── Interdisciplinary Agent ─────────────────────────────────
from app.agents.interdisciplinary_agent import InterdisciplinaryAgent

# ── Language Agent ──────────────────────────────────────────
from app.agents.language_agent import LanguageAgent

# ── Deep Work & Self-Understanding ──────────────────────────
from app.services.deep_work_service import (
    create_deep_work_protocol,
    generate_flow_state_protocol,
    guided_self_discovery,
    log_deep_work_session,
    reflection_journal_analysis,
    yoga_meditation_session,
)

# ── Speech Companion & Global Education ─────────────────────
from app.services.speech_global_service import (
    compare_education_systems,
    global_benchmark_report,
    live_speech_assistant,
    meeting_summary,
    prepare_speech,
    wisdom_tradition_curriculum,
)


# ════════════════════════════════════════════════════════════════
# ROUTERS
# ════════════════════════════════════════════════════════════════

socio_router = APIRouter(prefix="/socio-ethical")
research_router = APIRouter(prefix="/research")
interdisciplinary_router = APIRouter(prefix="/interdisciplinary")
language_router = APIRouter(prefix="/language")
deepwork_router = APIRouter(prefix="/deep-work")
self_router = APIRouter(prefix="/self")
speech_router = APIRouter(prefix="/speech")
global_edu_router = APIRouter(prefix="/global-edu")


# ════════════════════════════════════════════════════════════════
# REQUEST MODELS
# ════════════════════════════════════════════════════════════════


class ConceptRequest(BaseModel):
    concept: str
    subject: str
    grade: int = Field(10, ge=1, le=12)
    context: str = ""


class ResearchAbstractRequest(BaseModel):
    research_question: str
    hypothesis: str
    methodology: str
    findings: str
    conclusion: str
    grade: int = Field(10, ge=1, le=12)


class BridgeRequest(BaseModel):
    concept_a: str
    subject_a: str
    concept_b: str
    subject_b: str
    grade: int = 10


class LanguageRequest(BaseModel):
    target_language: str
    native_language: str = "Hindi"
    grade: int = 10
    context: str = "everyday conversation"


class VocabRequest(LanguageRequest):
    words: list[str] | None = None
    theme: str = "daily life"
    count: int = 10


class SentenceRequest(LanguageRequest):
    pattern: str


class StoryRequest(LanguageRequest):
    vocabulary_words: list[str] = []
    level: str = "beginner"
    theme: str = "adventure"


class ConversationRequest(LanguageRequest):
    scenario: str = "ordering food at a restaurant"
    level: str = "beginner"
    student_input: str = ""


class DeepWorkProtocolRequest(BaseModel):
    subject: str
    current_focus_duration_minutes: int = 20
    learning_goal: str


class DeepWorkSessionLog(BaseModel):
    subject: str
    planned_duration_minutes: int
    actual_duration_minutes: int
    distraction_count: int = 0
    quality: str = "average"  # excellent|good|average|poor
    notes: str = ""


class SelfDiscoveryRequest(BaseModel):
    stage: str = "identity"  # identity|strengths|purpose|relationships|cosmos
    grade: int = 10
    previous_reflections: list[str] = []


class JournalAnalysisRequest(BaseModel):
    journal_entries: list[str]


class YogaSessionRequest(BaseModel):
    purpose: str = "focus"  # focus|calm|energy|self-inquiry|sleep|morning
    duration_minutes: int = 10
    grade: int = 10


class SpeechPrepRequest(BaseModel):
    topic: str
    audience: str = "general audience"
    duration_minutes: int = 10
    key_points: list[str] = []


class LiveSpeechRequest(BaseModel):
    topic: str
    current_point: str


class MeetingSummaryRequest(BaseModel):
    meeting_transcript: str
    meeting_topic: str
    attendees: list[str] = []


# ════════════════════════════════════════════════════════════════
# SOCIO-ETHICAL ROUTES
# ════════════════════════════════════════════════════════════════


@socio_router.post("/overlay")
async def ethical_overlay(
    req: ConceptRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Generate a socio-ethical overlay for any concept being taught."""
    agent = SocioEthicalAgent(db=db, user_id=user.id)
    return await agent.ethical_overlay(
        concept=req.concept, subject=req.subject,
        grade=req.grade, context=req.context,
    )


@socio_router.post("/scenario")
async def civic_scenario(
    req: ConceptRequest,
    country: str = Query("India"),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Generate a real-world civic scenario where student must make ethical decisions."""
    agent = SocioEthicalAgent(db=db, user_id=user.id)
    scenario = await agent.civic_scenario(topic=req.concept, grade=req.grade, country=country)
    return {"scenario": scenario}


@socio_router.post("/great-lives")
async def great_lives_lesson(
    req: ConceptRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Connect this concept to a historical figure who embodied its ethical dimensions."""
    agent = SocioEthicalAgent(db=db, user_id=user.id)
    lesson = await agent.great_lives_lesson(subject=req.subject, concept=req.concept, grade=req.grade)
    return {"lesson": lesson}


# ════════════════════════════════════════════════════════════════
# MICRO-RESEARCH ROUTES
# ════════════════════════════════════════════════════════════════


@research_router.post("/spark")
async def research_spark(
    req: ConceptRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Turn a classroom concept into 3 genuine research questions."""
    agent = MicroResearchAgent(db=db, user_id=user.id)
    return await agent.spark_research_question(
        concept=req.concept, subject=req.subject, grade=req.grade, context=req.context,
    )


@research_router.post("/literature-guide")
async def literature_guide(
    req: ConceptRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Guide a student through a mini literature review for their research question."""
    agent = MicroResearchAgent(db=db, user_id=user.id)
    guide = await agent.literature_review_guide(
        research_question=req.concept, subject=req.subject, grade=req.grade,
    )
    return {"guide": guide}


@research_router.post("/design")
async def research_design(
    req: ConceptRequest,
    resources: str = Query("school lab, internet, survey tools"),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Create a feasible 5-week research design with methodology, variables, and timeline."""
    agent = MicroResearchAgent(db=db, user_id=user.id)
    return await agent.research_design(
        research_question=req.concept, grade=req.grade, resources_available=resources,
    )


@research_router.post("/abstract")
async def write_abstract(
    req: ResearchAbstractRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Write a publication-ready research abstract with submission platform suggestions."""
    agent = MicroResearchAgent(db=db, user_id=user.id)
    return await agent.write_micro_abstract(
        research_question=req.research_question,
        hypothesis=req.hypothesis,
        methodology=req.methodology,
        findings=req.findings,
        conclusion=req.conclusion,
        grade=req.grade,
    )


# ════════════════════════════════════════════════════════════════
# INTERDISCIPLINARY ROUTES
# ════════════════════════════════════════════════════════════════


@interdisciplinary_router.post("/web")
async def knowledge_web(
    req: ConceptRequest,
    depth: str = Query("standard"),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Build an interdisciplinary knowledge web: 5 domain connections + student challenge."""
    agent = InterdisciplinaryAgent(db=db, user_id=user.id)
    return await agent.build_knowledge_web(
        concept=req.concept, subject=req.subject, grade=req.grade, depth=depth,
    )


@interdisciplinary_router.post("/bridge")
async def concept_bridge(
    req: BridgeRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Draw a surprising bridge between two concepts from different subjects."""
    agent = InterdisciplinaryAgent(db=db, user_id=user.id)
    bridge = await agent.concept_bridge(
        concept_a=req.concept_a, subject_a=req.subject_a,
        concept_b=req.concept_b, subject_b=req.subject_b,
        grade=req.grade,
    )
    return {"bridge": bridge}


@interdisciplinary_router.post("/global-wisdom")
async def global_wisdom(
    req: ConceptRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Show how different global wisdom traditions (Vedic, Greek, Islamic…) understood this concept."""
    agent = InterdisciplinaryAgent(db=db, user_id=user.id)
    wisdom = await agent.global_knowledge_connection(
        concept=req.concept, subject=req.subject, grade=req.grade,
    )
    return {"global_wisdom": wisdom}


# ════════════════════════════════════════════════════════════════
# LANGUAGE LEARNING ROUTES
# ════════════════════════════════════════════════════════════════


@language_router.post("/vocabulary")
async def vocabulary_session(
    req: VocabRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Build vocabulary with etymology, memory hooks, cultural notes, and immersive story."""
    agent = LanguageAgent(db=db, user_id=user.id)
    return await agent.vocabulary_session(
        target_language=req.target_language, native_language=req.native_language,
        words=req.words, theme=req.theme, count=req.count, grade=req.grade,
    )


@language_router.post("/sentences")
async def sentence_framing(
    req: SentenceRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Teach sentence construction through pattern immersion with immersive dialogue."""
    agent = LanguageAgent(db=db, user_id=user.id)
    return await agent.sentence_framing_lesson(
        target_language=req.target_language, native_language=req.native_language,
        pattern=req.pattern, grade=req.grade, context=req.context,
    )


@language_router.post("/story")
async def immersive_story(
    req: StoryRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Create an immersive story-based comprehensible input session in the target language."""
    agent = LanguageAgent(db=db, user_id=user.id)
    return await agent.immersive_story(
        target_language=req.target_language, native_language=req.native_language,
        vocabulary_words=req.vocabulary_words, level=req.level, theme=req.theme,
    )


@language_router.post("/conversation")
async def conversational_practice(
    req: ConversationRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Live conversational practice with inline coaching and gentle error correction."""
    agent = LanguageAgent(db=db, user_id=user.id)
    return await agent.conversational_practice(
        target_language=req.target_language, native_language=req.native_language,
        scenario=req.scenario, level=req.level, student_input=req.student_input,
    )


@language_router.get("/pronunciation")
async def pronunciation_guide(
    target_language: str = Query(...),
    text: str = Query(...),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Detailed IPA + phonetic + cultural pronunciation guide for a word or phrase."""
    agent = LanguageAgent(db=db, user_id=user.id)
    return await agent.pronunciation_guide(target_language=target_language, text=text)


# ════════════════════════════════════════════════════════════════
# DEEP WORK ROUTES
# ════════════════════════════════════════════════════════════════


@deepwork_router.post("/protocol")
async def deep_work_protocol(
    req: DeepWorkProtocolRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Create a personalised 4-week deep work training protocol with yoga complement."""
    grade = getattr(user, "grade", 10) or 10
    return await create_deep_work_protocol(
        grade=grade, subject=req.subject,
        current_focus_duration_minutes=req.current_focus_duration_minutes,
        learning_goal=req.learning_goal,
        db=db, user_id=str(user.id),
    )


@deepwork_router.post("/session/log")
async def log_session(
    req: DeepWorkSessionLog,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Log a completed deep work session and receive AI coaching feedback."""
    return await log_deep_work_session(
        db=db, user_id=str(user.id),
        subject=req.subject,
        planned_duration_minutes=req.planned_duration_minutes,
        actual_duration_minutes=req.actual_duration_minutes,
        distraction_count=req.distraction_count,
        quality=req.quality,
        notes=req.notes,
    )


@deepwork_router.get("/flow-protocol")
async def flow_protocol(
    subject: str = Query(...),
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, str]:
    """Generate a personalised flow state entry protocol for a study session."""
    grade = getattr(user, "grade", 10) or 10
    protocol = await generate_flow_state_protocol(subject=subject, grade=grade)
    return {"flow_protocol": protocol}


# ════════════════════════════════════════════════════════════════
# SELF-UNDERSTANDING ROUTES
# ════════════════════════════════════════════════════════════════


@self_router.post("/discover")
async def self_discover(
    req: SelfDiscoveryRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Guided self-discovery (identity/strengths/purpose/relationships/cosmos)."""
    return await guided_self_discovery(
        stage=req.stage, grade=req.grade,
        previous_reflections=req.previous_reflections,
    )


@self_router.post("/reflect")
async def journal_analysis(
    req: JournalAnalysisRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """AI analysis of reflection journal entries for patterns, growth signals, and coaching."""
    return await reflection_journal_analysis(
        journal_entries=req.journal_entries, user_id=str(user.id), db=db,
    )


@self_router.post("/yoga-session")
async def yoga_session(
    req: YogaSessionRequest,
    user=Depends(get_current_user),
) -> dict[str, str]:
    """Personalised yoga/meditation/pranayama session for the student's current need."""
    session = await yoga_meditation_session(
        purpose=req.purpose, duration_minutes=req.duration_minutes, grade=req.grade,
    )
    return {"session": session}


# ════════════════════════════════════════════════════════════════
# SPEECH COMPANION ROUTES
# ════════════════════════════════════════════════════════════════


@speech_router.post("/prepare")
async def speech_prepare(
    req: SpeechPrepRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Comprehensive speech preparation: structure, Q&A prep, body language, reminder card."""
    return await prepare_speech(
        topic=req.topic, audience=req.audience,
        duration_minutes=req.duration_minutes,
        key_points=req.key_points,
        user_id=str(user.id), db=db,
    )


@speech_router.post("/assist")
async def speech_assist(
    req: LiveSpeechRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Real-time speech assistance: surface insights from Vision Storehouse mid-speech."""
    return await live_speech_assistant(
        topic=req.topic, current_point=req.current_point,
        user_id=str(user.id), db=db,
    )


@speech_router.post("/meeting-summary")
async def post_meeting_summary(
    req: MeetingSummaryRequest,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_async_session),
) -> dict[str, Any]:
    """Post-meeting extraction: core learnings, action items, insights auto-logged to portfolio."""
    return await meeting_summary(
        meeting_transcript=req.meeting_transcript,
        meeting_topic=req.meeting_topic,
        attendees=req.attendees,
        user_id=str(user.id), db=db,
    )


# ════════════════════════════════════════════════════════════════
# GLOBAL EDUCATION ROUTES
# ════════════════════════════════════════════════════════════════


@global_edu_router.get("/compare")
async def education_compare(
    aspect: str = Query("pedagogy", description="pedagogy|curriculum|assessment|equity|teacher_training"),
    user=Depends(get_current_user),
) -> dict[str, Any]:
    """Compare global education systems on a specific aspect with synthesis for India."""
    return await compare_education_systems(aspect=aspect)


@global_edu_router.get("/wisdom-tradition")
async def wisdom_tradition(
    tradition: str = Query("vedic", description="vedic|greek|islamic|confucian|indigenous|western_modern"),
    subject: str = Query(...),
    grade: int = Query(10, ge=1, le=12),
    user=Depends(get_current_user),
) -> dict[str, Any]:
    """Extract curriculum wisdom from a specific tradition for a subject."""
    return await wisdom_tradition_curriculum(tradition=tradition, subject=subject, grade=grade)


@global_edu_router.get("/benchmark")
async def education_benchmark(
    subject: str = Query(...),
    grade: int = Query(10, ge=1, le=12),
    user=Depends(get_current_user),
) -> dict[str, Any]:
    """Global benchmark for subject/grade: where India stands vs world-class standards."""
    return await global_benchmark_report(subject=subject, grade=grade)
