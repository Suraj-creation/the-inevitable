# **THE INEVITABLE — Core Tech Stack**

### *Agentic-First, Layer-Controllable, Future-Proof Architecture*

**Author:** Suraj Kumar
**Project:** The Inevitable
**Architecture Philosophy:** Every layer is an API. Every component is addressable. Every action is interceptable. Every agent is composable.

---

## **Table of Contents**

1. [Architecture Philosophy — Agentic-First Design](#i-philosophy)
2. [The Agentic Control Plane — The Meta-Layer](#ii-control-plane)
3. [Frontend Layer — Agent-Controllable UI](#iii-frontend)
4. [Backend Layer — Agent-Accessible API Surface](#iv-backend)
5. [Agent Orchestration Layer — Build Agents in Seconds](#v-orchestration)
6. [AI/ML Services Layer — Multi-Model Intelligence & Agentic RAG](#vi-ai-ml)
7. [Data Layer — Agent-Managed State & Knowledge](#vii-data)
8. [Real-Time Communication Layer](#viii-realtime)
9. [Search & Agentic Retrieval Layer](#ix-search)
10. [AR/VR & Immersive Experience Layer](#x-ar-vr)
11. [Infrastructure & Deployment Layer](#xi-infrastructure)
12. [Security, Auth & Access Control Layer](#xii-security)
13. [Monitoring, Observability & Agent Debugging](#xiii-monitoring)
14. [Development Workflow & Tooling](#xiv-dev-workflow)
15. [Technology Summary Matrix](#xv-summary-matrix)
16. [Architecture Diagrams](#xvi-diagrams)
17. [Future-Proofing & Extensibility Strategy](#xvii-future-proofing)
18. [Free-Tier & Zero-Cost Production Guide](#xviii-free-tier-guide)

---

## **I. Architecture Philosophy — Agentic-First Design** <a id="i-philosophy"></a>

### Core Principle

> *"The application does not exist as a static product. It exists as a living, self-modifying system where AI agents have sovereign control over every layer — from the pixel on screen to the byte in the database."*

### The Five Laws of This Architecture

| Law | Description |
|-----|-------------|
| **1. Everything Is an API** | Every component, every button, every database table, every configuration — is exposed via a programmatic interface that agents can call |
| **2. Everything Is Addressable** | Every UI element has a unique ID in a global component registry. Every backend service has a discoverable endpoint. Nothing is hidden from agents. |
| **3. Everything Is Interceptable** | Every user action, every system event, every data mutation emits an event that agents can intercept, modify, augment, or override |
| **4. Everything Is Composable** | Agents are built from smaller agents. Components are built from smaller components. The entire system is fractal — self-similar at every scale |
| **5. Everything Is Hot-Swappable** | Any component, any agent, any model, any configuration can be replaced at runtime without downtime or redeployment |

### What This Enables

- **Change any button** — Agents can modify any UI element's behavior, appearance, visibility, or logic in real-time
- **Automate any workflow** — Any sequence of actions across any layer can be orchestrated by an agent
- **Build agents in seconds** — An Agent Factory with templates, composable tools, and declarative definitions
- **Modify at scale** — One agent can cascade changes across thousands of components, routes, or configurations simultaneously
- **Future-proof everything** — The plugin architecture means any new technology slots in without rewriting existing code

---

## **II. The Agentic Control Plane — The Meta-Layer** <a id="ii-control-plane"></a>

> *This is the single most critical architectural innovation. The Agentic Control Plane (ACP) is the meta-layer that sits across ALL other layers, giving agents sovereign access to the entire application.*

### Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                     AGENTIC CONTROL PLANE (ACP)                         │
│                                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │  Component    │  │   Event      │  │   Config     │  │   Agent     │  │
│  │  Registry     │  │   Bus        │  │   Store      │  │   Factory   │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬──────┘  │
│         │                 │                 │                  │          │
│  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴──────┐  │
│  │  Feature      │  │   Action     │  │   Plugin     │  │   Tool      │  │
│  │  Flags        │  │   Interceptor│  │   System     │  │   Registry  │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐    │
│  │                    AGENT PROTOCOL (A2A + MCP)                    │    │
│  │         Standardized Agent-to-Agent & Tool Communication        │    │
│  └──────────────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────┘
         │              │              │              │
    ┌────┴────┐   ┌────┴────┐   ┌────┴────┐   ┌────┴────┐
    │Frontend │   │Backend  │   │  Data   │   │  Infra  │
    │ Layer   │   │ Layer   │   │  Layer  │   │  Layer  │
    └─────────┘   └─────────┘   └─────────┘   └─────────┘
```

### ACP Sub-Systems

#### 1. Component Registry

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Global UI Registry** | Custom React Registry + Zustand | Every React component is registered with a unique `componentId`, its props schema, and its current state — agents can query, modify, or replace any component |
| **Server-Driven UI (SDUI)** | Next.js Server Components + JSON Schema | The backend (and agents) can dictate what the frontend renders — component trees are defined as JSON, enabling agents to restructure entire pages |
| **Component Versioning** | Registry with rollback | Every component modification is versioned — agents can roll back any change instantly |
| **Dynamic Component Injection** | React.lazy + Suspense + Module Federation | Agents can inject entirely new components into the running application without reload |

#### 2. Event Bus

| Feature | Technology | Description |
|---------|-----------|-------------|
| **System Event Stream** | Apache Kafka / NATS | Every action in the system (user click, API call, DB write, agent decision) emits a typed event |
| **Event Interception** | Custom Middleware | Agents can subscribe to any event pattern and intercept, modify, or block events before they reach their destination |
| **Event Replay** | Kafka Streams + EventStore | Full event history for debugging, auditing, and agent training |
| **Cross-Layer Events** | WebSocket Bridge | Events flow seamlessly between frontend, backend, and infrastructure layers |

#### 3. Config Store

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Centralized Configuration** | etcd / Consul / Custom Redis | Every application setting — from button colors to model parameters — is stored in a centralized, agent-accessible config store |
| **Dynamic Reconfiguration** | Config hot-reload with watchers | Agents modify configs at runtime, and changes propagate instantly to all affected components |
| **Schema Validation** | JSON Schema / Pydantic | Every config change is validated against a schema before application |
| **Config Versioning** | Git-backed config history | Every config change is version-controlled with full audit trail |

#### 4. Agent Factory

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Declarative Agent Definitions** | YAML/JSON Agent Blueprints | Define an agent with a YAML file: name, system prompt, tools, memory, guardrails — deploy in seconds |
| **Agent Templates** | Pre-built templates library | 50+ templates for common agent patterns: Q&A, Research, Tutor, Code Review, Data Analysis, etc. |
| **Composable Tool Registry** | MCP (Model Context Protocol) | A registry of 200+ tools (APIs, functions, data sources) that any agent can access — plug and play |
| **Hot-Deploy Agents** | FastAPI + LangGraph runtime | New agents go live without restarting the application — true hot-deployment |
| **Sub-Agent Spawning** | LangGraph sub-graphs | Any agent can programmatically spawn sub-agents for delegated tasks — hierarchical orchestration |
| **Agent Versioning** | Git-backed agent configs | Every agent version is tracked — A/B test agents, roll back safely |

#### 5. Feature Flags

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Agent-Controlled Flags** | Custom Feature Flag Engine | Agents can enable/disable any feature for any user segment at runtime |
| **Graduated Rollouts** | Percentage-based targeting | Agents can roll out new features to 1%, 10%, 50%, 100% of users programmatically |
| **Conditional Logic** | Rule engine with expressions | Flags can have complex conditions: user role, time of day, performance metrics, agent decisions |
| **Real-Time Updates** | WebSocket push to clients | Flag changes take effect instantly without page reload |

#### 6. Action Interceptor

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Pre-Action Hooks** | Middleware chain pattern | Before any action executes (button click, form submit, API call), agents can inject logic |
| **Post-Action Hooks** | Event-driven callbacks | After any action completes, agents can trigger follow-up actions, logging, or analysis |
| **Action Override** | Priority-based interception | Agents can completely override the default behavior of any action |
| **Action Composition** | Pipeline pattern | Multiple agents can chain their modifications to a single action |

#### 7. Plugin System

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Hot-Loadable Plugins** | Module Federation (Webpack 5) / Vite Plugin API | New functionality can be added as plugins without modifying core code |
| **Plugin SDK** | TypeScript SDK + Python SDK | Developers and agents can write plugins in TypeScript (frontend) or Python (backend) |
| **Plugin Marketplace** | Internal registry | A marketplace of community and first-party plugins |
| **Lifecycle Hooks** | Install → Activate → Run → Deactivate → Uninstall | Full lifecycle management for every plugin |

#### 8. Tool Registry (MCP-Based)

| Feature | Technology | Description |
|---------|-----------|-------------|
| **Model Context Protocol** | MCP Standard | Every external tool, API, database, and service is wrapped as an MCP tool — a standardized interface that any agent can call |
| **Tool Discovery** | Auto-discovery + Registry API | Agents can discover available tools dynamically — no hardcoding |
| **Tool Composition** | Pipeline builder | Tools can be chained into pipelines: scrape → parse → analyze → store → notify |
| **Tool Sandboxing** | Container-isolated execution | Each tool runs in a sandboxed environment for security |

---

## **III. Frontend Layer — Agent-Controllable UI** <a id="iii-frontend"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Framework** | **Next.js 15 (App Router)** | Server Components for SDUI, streaming SSR, edge rendering, middleware for agent hooks |
| **Language** | **TypeScript 5.x** | Type safety across the entire frontend — agents work with typed schemas, not guesswork |
| **Component Library** | **shadcn/ui + Radix UI** | Headless, fully controllable, accessible primitives — no opinionated styling that fights agent modifications |
| **Styling** | **Tailwind CSS 4** | Utility-first, programmatic styling — agents can compose classes dynamically without CSS conflicts |
| **State Management** | **Zustand + React Query (TanStack Query)** | Zustand for client state (agent-controllable stores), React Query for server state (cache, sync, mutations) |
| **Form System** | **React Hook Form + Zod** | Schema-driven forms — agents can generate, validate, and modify forms from schemas |
| **Animation** | **Framer Motion** | Declarative animations — agents can define animations programmatically |
| **Rich Text** | **Tiptap (ProseMirror)** | Extensible, schema-based editor — agents can programmatically manipulate document content |
| **Code Editor** | **Monaco Editor (VS Code Engine)** | Full IDE capabilities, extension API — agents can control editor behavior, inject code, run diagnostics |
| **Data Visualization** | **D3.js + Recharts + Visx** | Low-level control (D3) + React integration (Recharts) for agent-generated visualizations |
| **PDF Rendering** | **react-pdf + PDF.js** | PDF viewing with agent-powered text selection and expansion |
| **Real-Time UI** | **Socket.io Client** | Live updates from agents — component state changes propagate instantly |
| **3D/WebGL** | **React Three Fiber (Three.js)** | 3D visualizations, simulations, AR/VR content — agent-controllable scenes |

### Agent-Controllable UI Architecture

```
┌──────────────────────────────────────────────────────┐
│                  NEXT.JS APP ROUTER                   │
│                                                       │
│  ┌─────────────────────────────────────────────────┐  │
│  │           SERVER-DRIVEN UI ENGINE                │  │
│  │  JSON Component Tree → React Render → Screen    │  │
│  │  (Agents modify the JSON → UI updates live)     │  │
│  └──────────────────────┬──────────────────────────┘  │
│                         │                              │
│  ┌──────────────────────┴──────────────────────────┐  │
│  │           COMPONENT REGISTRY                     │  │
│  │  componentId → Component + Props Schema + State  │  │
│  │  Agent API: get / set / replace / remove / add   │  │
│  └──────────────────────┬──────────────────────────┘  │
│                         │                              │
│  ┌──────────────────────┴──────────────────────────┐  │
│  │           EVENT CAPTURE LAYER                    │  │
│  │  Every user interaction → Event Bus → Agents     │  │
│  │  onClick, onScroll, onType, onNavigate, etc.    │  │
│  └──────────────────────┬──────────────────────────┘  │
│                         │                              │
│  ┌──────────────────────┴──────────────────────────┐  │
│  │           STATE BRIDGE (Zustand)                 │  │
│  │  Agent-writable stores for every UI domain       │  │
│  │  Auth, Theme, Layout, Modal, Notification, etc. │  │
│  └─────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
```

### How Agents Control the Frontend

| Capability | Mechanism |
|------------|-----------|
| **Change a button's text/color/action** | Agent calls `componentRegistry.update('btn-submit', { text: 'Processing...', variant: 'loading' })` |
| **Hide/show any section** | Agent sets feature flag or directly toggles component visibility via registry |
| **Inject a new component** | Agent publishes a Server-Driven UI update with a new component node in the tree |
| **Modify page layout** | Agent updates the layout JSON in the SDUI engine — columns, order, spacing all change |
| **Trigger animations** | Agent dispatches animation events through the event bus |
| **Change navigation flow** | Agent modifies the route configuration or middleware logic |
| **Modify form fields** | Agent updates the Zod schema and React Hook Form config — fields add/remove/reorder dynamically |
| **Real-time data overlay** | Agent pushes data through WebSocket → Zustand store updates → components re-render |

---

## **IV. Backend Layer — Agent-Accessible API Surface** <a id="iv-backend"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Framework** | **FastAPI (Python 3.12+)** | Async-first, auto-generated OpenAPI docs, Pydantic models — agents can discover and call any endpoint via schema |
| **Backend-as-a-Service** | **InsForge (OSS)** | The Backend for Agentic Engineering — provides Postgres, Auth (OAuth), Cloud Storage, Serverless Functions, Realtime, AI Integration, and Deployment as a unified agentic backend. 1.6× faster, 30% fewer tokens, 1.7× higher accuracy than alternatives for agent-driven tasks. MCP-native — agents build backend logic directly. Open-source with self-hosted option |
| **API Protocol** | **REST + GraphQL + gRPC** | REST for simple CRUD, GraphQL for flexible queries (agents compose their own queries), gRPC for internal high-performance agent-to-service calls |
| **GraphQL Engine** | **Strawberry GraphQL** | Code-first GraphQL with Python type hints — agents dynamically compose queries |
| **Task Queue** | **Celery + Redis** | Long-running agent tasks (research, content generation, analysis) run asynchronously without blocking |
| **Background Jobs** | **APScheduler + Celery Beat** | Scheduled agent tasks: daily revision reminders, weekly reports, content curation cycles |
| **WebSocket Server** | **FastAPI WebSockets + Socket.IO** | Bidirectional real-time communication for agent-driven live updates |
| **API Gateway** | **Traefik (OSS, fully free)** | Centralized routing, rate limiting, auth, and agent-level API access control — completely open-source, no enterprise license needed |
| **Service Mesh** | **Linkerd / Istio (Future)** | Service-to-service communication with observability, retries, and circuit breakers |

### InsForge — Agentic Backend Architecture

InsForge unifies the backend primitives that agents need most, eliminating the overhead of wiring Postgres + Auth + Storage + Realtime + Functions separately:

| InsForge Primitive | What It Replaces/Augments | Agentic Benefit |
|-------------------|--------------------------|----------------|
| **Postgres Database** | Standalone PostgreSQL setup & migrations | Agents create tables, run queries, manage schemas via MCP — zero config |
| **Authentication** | NextAuth.js standalone setup | OAuth (Google, GitHub, etc.) out of the box — agents manage auth flows directly |
| **Cloud Storage** | MinIO setup for basic file storage | Agents upload, serve, and manage files — images, PDFs, media — through MCP tools |
| **Serverless Functions** | Custom Celery workers for simple tasks | Deploy backend logic as functions — agents write, deploy, and invoke them in seconds |
| **Realtime** | Custom Socket.IO / SSE setup | Data changes propagate in real-time to all connected clients — agents trigger live updates natively |
| **AI Integration** | Manual LLM API wiring | Built-in AI model gateway — agents connect to any model provider through InsForge |
| **Deployment** | Manual Docker + CI/CD | One-command deployment — agents ship entire app stacks |

> **Architecture Decision:** FastAPI remains the **primary custom API server** for complex agent orchestration, multi-agent workflows, and the Agentic Control Plane. InsForge serves as the **rapid agentic backend layer** for CRUD, auth, storage, realtime, and serverless functions — the two work in concert, not competition.

### Backend Architecture for Agent Control

```
┌───────────────────────────────────────────────────────────┐
│                     API GATEWAY (Traefik)                  │
│           Rate Limiting · Auth · Agent Routing             │
├───────────────────────────────────────────────────────────┤
│                                                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐   │
│  │   REST API   │  │ GraphQL API │  │   gRPC Services │   │
│  │  (FastAPI)   │  │ (Strawberry)│  │  (Agent-to-     │   │
│  │  Public +    │  │  Flexible   │  │   Agent calls)  │   │
│  │  Agent APIs  │  │  Queries    │  │                 │   │
│  └──────┬──────┘  └──────┬──────┘  └───────┬─────────┘   │
│         │                │                  │              │
│  ┌──────┴────────────────┴──────────────────┴──────────┐  │
│  │              MIDDLEWARE PIPELINE                      │  │
│  │  Auth → Rate Limit → Agent Hook → Validate → Execute │  │
│  │                                                       │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │  AGENT HOOK MIDDLEWARE                           │  │  │
│  │  │  Pre-execution: Agents can modify request       │  │  │
│  │  │  Post-execution: Agents can modify response     │  │  │
│  │  │  Override: Agents can replace entire handler     │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐   │
│  │  Celery      │  │  Event      │  │  Plugin         │   │
│  │  Workers     │  │  Emitters   │  │  Endpoints      │   │
│  └─────────────┘  └─────────────┘  └─────────────────┘   │
└───────────────────────────────────────────────────────────┘
```

### Agent-Accessible API Surface

| API Domain | Endpoints | Agent Access Level |
|-----------|-----------|-------------------|
| **User Management** | CRUD users, profiles, preferences, roles | Full read/write |
| **Content Management** | Lessons, courses, curricula, assessments | Full CRUD + generation |
| **Agent Management** | Create, configure, deploy, monitor, retire agents | Full lifecycle control |
| **Component Management** | Read/update/replace UI components via SDUI API | Full control |
| **Config Management** | Read/update all application configuration | Full control with validation |
| **Feature Flags** | CRUD flags, targeting rules, rollout percentages | Full control |
| **Event Management** | Subscribe, publish, replay events | Full pub/sub |
| **Analytics** | Read/query all analytics data, generate reports | Read + report generation |
| **File Management** | Upload, transform, serve, delete files | Full CRUD |
| **Notification** | Send push, email, in-app, SMS notifications | Full send control |
| **Search** | Query semantic search, full-text search | Read + index management |
| **Database Operations** | Raw queries (sandboxed), migrations, schema updates | Controlled access with sandboxing |

---

## **V. Agent Orchestration Layer — Build Agents in Seconds** <a id="v-orchestration"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Agent Framework** | **LangGraph** | State-machine-based agent orchestration with cycles, branches, human-in-the-loop — the most powerful control flow for complex agents |
| **Agent Modeling** | **PydanticAI** | Structured, typed agent outputs with validation — every agent response is a Pydantic model, not raw text |
| **Tool Protocol** | **MCP (Model Context Protocol)** | Standardized tool interface — any tool is callable by any agent through a universal protocol |
| **Agent Communication** | **A2A (Agent-to-Agent Protocol)** | Google's open standard for inter-agent communication — agents discover, communicate, and delegate to each other |
| **Prompt Management** | **DSPy + Custom DSP Engine** | Programmatic prompt optimization — Dynamic System Prompting generates optimal prompts based on learner state |
| **Memory System** | **Mem0 + Custom Long-Term Memory** | Persistent agent memory across sessions — every agent remembers every interaction |
| **Guardrails** | **Guardrails AI + NeMo Guardrails** | Input/output validation, content safety, hallucination detection — every agent output is verified |
| **Agent Evaluation** | **Ragas + DeepEval** | Automated evaluation of agent quality — accuracy, faithfulness, relevance, toxicity |
| **Tracing & Debugging** | **Langfuse (OSS, self-hosted)** | Full trace of every agent decision, every tool call, every LLM invocation — visual debugging, fully open-source, unlimited, zero cost |

### Agent Factory — Build Agents in Seconds

```yaml
# Example: Create a new agent in 30 seconds with a YAML definition
agent:
  name: "Quantum Physics Tutor"
  id: "agent-quantum-tutor-v1"
  type: "tutor"
  
  model:
    provider: "google"
    name: "gemini-2.5-pro"
    temperature: 0.3
    
  system_prompt: |
    You are an expert quantum physics tutor for The Inevitable platform.
    Adapt your teaching to the student's {learning_style} and {mastery_level}.
    Use the Socratic method. Never give direct answers — guide discovery.
    
  tools:
    - mcp://knowledge-base/search
    - mcp://wolfram-alpha/compute
    - mcp://diagram-generator/create
    - mcp://practice-generator/create-problem
    - mcp://student-profile/read
    
  memory:
    type: "persistent"
    provider: "mem0"
    context_window: 128000
    
  guardrails:
    - no_harmful_content
    - factual_accuracy_check
    - age_appropriate
    - curriculum_aligned
    
  sub_agents:
    - concept_explainer
    - problem_solver
    - analogy_generator
    
  triggers:
    - event: "student.selects.quantum_physics"
    - event: "student.asks.quantum_question"
    
  deploy:
    mode: "hot"
    auto_scale: true
```

### The 18+ Specialized Agents — Orchestration Map

```
                    ┌────────────────────┐
                    │  SUPERVISOR AGENT  │
                    │  (LangGraph Root)  │
                    └────────┬───────────┘
                             │
            ┌────────────────┼────────────────────┐
            │                │                     │
     ┌──────┴──────┐  ┌─────┴──────┐  ┌──────────┴──────────┐
     │ STUDENT MODE │  │EDUCATOR    │  │ SYSTEM AGENTS       │
     │ AGENTS       │  │MODE AGENTS │  │ (Infrastructure)    │
     └──────┬──────┘  └─────┬──────┘  └──────────┬──────────┘
            │                │                     │
   ┌────────┤         ┌─────┤              ┌──────┤
   │        │         │     │              │      │
 To-Do   Auto-Note  Content Research   Config   Deploy
 Agent   Builder    Curation Assistant Agent    Agent
   │        │         │     │              │      │
 Practice Revision  Lesson  Assessment  Monitor Feature
 Mode    Agent     Planning Generator   Agent   Flag Agent
   │        │         │     │
 World   Socio-    Progress Grading
 Today   Ethical   Tracking Automation
   │        │         │     │
 Micro-  Inter-    Prof.   Transcription
 Research discipl. Dev.    Agent
   │
 Concept
 Mastery
 Validator
```

### Agent-to-Agent Communication Protocol

| Feature | Description |
|---------|-------------|
| **Agent Discovery** | Agents publish their capabilities to a registry — other agents can discover and invoke them |
| **Task Delegation** | Any agent can delegate a sub-task to another agent and await the result |
| **Parallel Execution** | Multiple sub-agents execute simultaneously — results are aggregated by the parent |
| **Agent Negotiation** | Agents can negotiate resource allocation, priority, and execution order |
| **Shared Context** | Agents can share context through a shared memory space without repeated LLM calls |
| **Hierarchical Control** | Supervisor → Manager → Worker agent hierarchies with clear authority chains |

### Sub-Agent Spawning (Dynamic Agent Creation)

```python
# Python SDK — Spawn a sub-agent at runtime
from inevitable.agents import AgentFactory, AgentConfig

# Create a sub-agent in 3 lines
sub_agent = AgentFactory.spawn(
    template="research_assistant",
    config=AgentConfig(
        name="Socrates Analysis Agent",
        tools=["knowledge_search", "web_scrape", "summarize"],
        system_prompt="Research Socrates' teaching methods and produce a structured analysis.",
        parent_agent_id="agent-philosophy-tutor",
        ttl="1_hour",  # Auto-terminate after 1 hour
    )
)

# The sub-agent runs, produces results, and reports back to parent
result = await sub_agent.execute(task="Analyze Socratic method effectiveness in STEM education")
```

---

## **VI. AI/ML Services Layer — Multi-Model Intelligence & Agentic RAG** <a id="vi-ai-ml"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Primary LLM** | **Google Gemini 2.5 Pro/Flash** | Massive context window (1M+ tokens), multimodal (text, image, audio, video), strong reasoning |
| **Secondary LLM** | **Anthropic Claude (Sonnet/Opus)** | Superior instruction following, nuanced analysis, long-form writing |
| **Tertiary LLM** | **OpenAI GPT-4o / o3** | Strong coding, structured output, function calling reliability |
| **Open-Source LLMs** | **Llama 4, Mistral, Qwen 3** | Self-hosted for privacy-sensitive tasks, fine-tuning, cost optimization |
| **Model Router** | **LiteLLM / Custom Router** | Unified API across all LLM providers — automatic fallback, load balancing, cost optimization |
| **Self-Hosted Inference** | **vLLM + NVIDIA TensorRT-LLM** | High-throughput, low-latency serving of open-source models on own infrastructure |
| **Math & Reasoning** | **WolframAlpha API + Gemini** | Symbolic computation, step-by-step mathematical proofs, scientific calculations |
| **Embeddings** | **Gemini Embeddings (free tier) + HuggingFace sentence-transformers (OSS, self-hosted)** | High-quality vector representations — Gemini embedding API has free tier, HuggingFace models (all-MiniLM-L6, BGE, E5) are fully open-source and self-hosted |
| **Speech-to-Text** | **Whisper (OpenAI, self-hosted)** | Real-time transcription for lectures, meetings, voice-based learning — fully open-source, runs locally, zero API cost |
| **Text-to-Speech** | **Piper TTS (OSS) + Edge TTS (free) + Google Cloud TTS (free tier: 4M chars/mo)** | Natural, expressive voice output — Piper is fully open-source with 100+ voices, Edge TTS uses Microsoft's free API, Google TTS free tier as backup |
| **Image Generation** | **Gemini Imagen + Stable Diffusion** | Diagram generation, visual explanations, educational illustrations |
| **Video Understanding** | **Gemini 2.5 Pro (Native)** | Analyze lecture videos, extract key concepts, generate timestamps and summaries |
| **Fine-Tuning Pipeline** | **Axolotl + Unsloth + LoRA** | Fine-tune domain-specific models on The Inevitable's proprietary educational data |
| **Model Evaluation** | **lm-eval-harness + Custom Benchmarks** | Rigorous evaluation of all models against educational quality benchmarks |

### Multi-Model Strategy

```
┌─────────────────────────────────────────────────────┐
│                 MODEL ROUTER (LiteLLM)               │
│     Unified API · Smart Routing · Cost Optimization  │
├──────────┬──────────┬──────────┬────────────────────┤
│          │          │          │                      │
│  Gemini  │  Claude  │  GPT-4o  │  Self-Hosted        │
│  2.5 Pro │  Sonnet  │    o3    │  (Llama/Mistral)    │
│          │          │          │                      │
│ Teaching │ Analysis │  Coding  │  Privacy-Sensitive   │
│ Tutoring │ Writing  │  Struct. │  Domain-Specific     │
│ Research │ Nuanced  │  Output  │  Fine-Tuned          │
└──────────┴──────────┴──────────┴────────────────────┘
                         │
              ┌──────────┴──────────┐
              │   DOMAIN LLMs       │
              │  (Fine-Tuned)       │
              │                     │
              │  Physics LLM        │
              │  Chemistry LLM      │
              │  Mathematics LLM    │
              │  History LLM        │
              │  Literature LLM     │
              │  Programming LLM    │
              │  Philosophy LLM     │
              └─────────────────────┘
```

### Agentic RAG Pipeline (Reasoning-Based + Vector-Based Hybrid)

> *This is not traditional RAG. This is Agentic RAG — where agents autonomously decide when, what, and how to retrieve, evaluate results, self-correct, and chain multiple retrieval strategies. The agent plans retrieval, not the developer.*

#### Retrieval Strategy Router

The Agentic RAG system uses a **dual-path retrieval architecture**:

```
┌─────────────────────────────────────────────────────────────┐
│                  AGENTIC RAG ORCHESTRATOR                    │
│          (Agent decides retrieval strategy per query)        │
├─────────────────────────┬───────────────────────────────────┤
│                         │                                    │
│  PATH A: REASONING-     │  PATH B: VECTOR-BASED             │
│  BASED (PageIndex)      │  (Traditional Enhanced)            │
│                         │                                    │
│  • Long documents       │  • Short-form content              │
│  • Textbooks & PDFs     │  • Cross-document search           │
│  • Research papers      │  • Conversational context          │
│  • Financial reports    │  • Multi-modal content             │
│  • Legal/technical docs │  • Real-time web results           │
│                         │                                    │
│  Tree-index → Reasoning │  Embedding → Vector Search         │
│  → Section retrieval    │  → Reranking → Assembly            │
│  98.7% accuracy         │  Semantic similarity               │
└─────────────────────────┴───────────────────────────────────┘
```

#### Path A: PageIndex — Vectorless, Reasoning-Based Retrieval

| Stage | Technology | Description |
|-------|-----------|-------------|
| **Document Ingestion** | PageIndex (MIT, OSS) | Transforms PDF documents into hierarchical semantic tree structures — like an intelligent "table of contents" optimized for LLM reasoning |
| **Tree Index Generation** | PageIndex Tree Builder | Generates a structured tree index with sections, summaries, and page references — no chunking, no vectors, no embedding |
| **Reasoning-Based Retrieval** | PageIndex Tree Search + LLM | LLM reasons over the tree index to navigate to the most relevant sections — simulates how human experts find information in complex documents |
| **Section Extraction** | PageIndex Context Extractor | Extracts the exact relevant pages/sections identified by reasoning, with full context preserved |
| **Citation** | Native page & section references | Every retrieval is traceable to exact pages, sections, and tree nodes — no opaque "vibe retrieval" |

**Why PageIndex for Education:**
- CBSE textbooks (Class 1-12) → tree-indexed, reasoning-navigated, perfectly structured
- Research papers → hierarchical sections navigated by reasoning, not similarity
- Course materials → natural document structure preserved, not artificially chunked
- 98.7% accuracy on professional document QA (FinanceBench benchmark — SOTA)
- OCR-free vision-based RAG for scanned/image PDFs
- Self-hostable, MIT licensed, zero cost

#### Path B: Vector-Based Retrieval (Enhanced)

| Stage | Technology | Description |
|-------|-----------|-------------|
| **Document Ingestion** | LlamaIndex + Unstructured.io | Parse PDFs, DOCX, PPTX, videos, images into structured chunks |
| **Chunking Strategy** | Semantic chunking + overlap | Intelligent splitting that preserves meaning boundaries |
| **Embedding** | Gemini Embeddings (free tier) + HuggingFace (OSS) | High-dimensional vector representations |
| **Vector Storage** | Qdrant (OSS, self-hosted) + pgvector (built into PostgreSQL) | Scalable, low-latency vector similarity search — both fully free, unlimited vectors |
| **Hybrid Search** | Vector + BM25 keyword search | Combines semantic understanding with exact keyword matching |
| **Reranking** | FlashRank (OSS) / HuggingFace Cross-Encoder (self-hosted) | Re-orders retrieved chunks by relevance — fully free, no API costs |
| **Context Assembly** | Custom context window manager | Assembles retrieved chunks with conversation history within token limits |
| **Citation** | Source attribution system | Every AI response cites its sources with page numbers and confidence scores |

#### Agentic RAG Behavior — What Makes It "Agentic"

| Capability | Description |
|------------|-------------|
| **Query Planning** | Agent analyzes the query and decides: use PageIndex (document-specific reasoning), vector search (cross-document semantic), web search (fresh data), or all three |
| **Multi-Step Retrieval** | If first retrieval is insufficient, agent autonomously refines the query, tries different strategies, or searches deeper in the tree index |
| **Self-Evaluation** | Agent evaluates retrieved context for relevance and completeness before generating a response — re-retrieves if confidence is low |
| **Source Routing** | Agent routes to the optimal retrieval path based on document type: PageIndex for textbooks/papers, vector for notes/conversations, web for current events |
| **Context Fusion** | Agent merges results from multiple retrieval paths into a unified, coherent context — no duplicate information, optimal token usage |
| **Iterative Refinement** | Agent can decompose complex questions into sub-queries, retrieve for each, and synthesize a comprehensive answer |
| **Memory-Augmented Retrieval** | Agent incorporates learner's past interactions, notes, and mastery level into retrieval — personalizing what context is most relevant |

---

## **VII. Data Layer — Agent-Managed State & Knowledge** <a id="vii-data"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Primary Database** | **PostgreSQL 16 + pgvector** | Relational data + native vector search — user profiles, courses, progress, assessments, all with embedding search |
| **ORM** | **SQLAlchemy 2.0 + Alembic** | Type-safe database queries with automatic migration management — agents can trigger migrations |
| **Cache Layer** | **Redis 7 (Cluster Mode)** | Session state, rate limiting, real-time leaderboards, pub/sub for live updates, agent state caching |
| **Vector Database** | **Qdrant (OSS, self-hosted)** | Purpose-built vector search at scale — fully open-source, self-hosted, unlimited vectors, zero cost |
| **Document Store** | **MongoDB (Optional)** | Flexible schema for educational content, agent configurations, plugin data |
| **Graph Database** | **Neo4j** | Knowledge graphs — concept relationships, prerequisite chains, interdisciplinary connections |
| **Time-Series** | **TimescaleDB (PostgreSQL Extension)** | Learning analytics over time — track progress, engagement, mastery curves |
| **Object Storage** | **MinIO (Self-Hosted S3)** | PDFs, images, videos, audio files, model weights, backups |
| **Search Engine** | **Meilisearch / Elasticsearch** | Full-text search across all educational content with typo tolerance |

### Data Architecture for Agent Control

```
┌─────────────────────────────────────────────────────────────┐
│                    AGENT DATA ACCESS LAYER                   │
│           (Every data operation is agent-interceptable)      │
├──────┬──────────┬───────────┬──────────┬───────────────────┤
│      │          │           │          │                    │
│  PostgreSQL  Redis     Qdrant      Neo4j      MinIO        │
│  (Relational) (Cache)  (Vectors)  (Graph)    (Objects)     │
│      │          │           │          │                    │
│  Users       Session    Embeddings Knowledge  Files        │
│  Courses     Cache      Semantic   Concept    Media        │
│  Progress    Pub/Sub    Search     Maps       Documents    │
│  Assessments Rate Limit Agentic RAG Relations Backups      │
│  InsForge    Leaderboard PageIndex  Prereqs                │
│  (BaaS)     Agent State (Tree Idx) Dependencies            │

└─────────────────────────────────────────────────────────────┘
```

### Agent Data Operations

| Operation | Description |
|-----------|-------------|
| **Schema Evolution** | Agents can propose and execute database migrations through a controlled pipeline |
| **Dynamic Queries** | Agents compose SQL/GraphQL queries based on natural language user requests |
| **Data Pipelines** | Agents orchestrate ETL pipelines — ingest, transform, load educational content |
| **Backup & Restore** | Infrastructure agents manage automated backups with point-in-time restore |
| **Data Analysis** | Analytics agents run complex queries and generate insights autonomously |

---

## **VIII. Real-Time Communication Layer** <a id="viii-realtime"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **WebSocket Server** | **Socket.IO (Server + Client)** | Reliable bidirectional communication with automatic reconnection, rooms, namespaces |
| **Video/Audio/Screen** | **WebRTC + LiveKit** | Peer-to-peer and SFU-based real-time video, audio, screen sharing for live classes and tutoring |
| **Server-Sent Events** | **FastAPI SSE** | Lightweight one-way streaming for agent responses, progress updates, notifications |
| **Message Broker** | **NATS / Apache Kafka** | High-throughput event streaming between services and agents |
| **Presence System** | **Redis Pub/Sub + Socket.IO** | Real-time user presence — who's online, who's active, what they're working on |
| **InsForge Realtime** | **InsForge Realtime Subscriptions** | Database-level real-time: subscribe to table changes, row inserts/updates/deletes — agents react to data mutations instantly without custom WebSocket wiring. Complements Socket.IO for data-driven live updates |

### Real-Time Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Student    │◄───►│  Socket.IO   │◄───►│   Agent      │
│   Browser    │     │  Server      │     │   System     │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                     ┌──────┴───────┐
                     │  LiveKit     │
                     │  (WebRTC     │
                     │   SFU)       │
                     └──────┬───────┘
                            │
              ┌─────────────┼─────────────┐
              │             │             │
        ┌─────┴────┐  ┌────┴─────┐  ┌────┴─────┐
        │ Live     │  │ Screen   │  │ Voice    │
        │ Classes  │  │ Sharing  │  │ Tutoring │
        └──────────┘  └──────────┘  └──────────┘
```

### Agent-Driven Real-Time Features

| Feature | Description |
|---------|-------------|
| **Live Agent Responses** | Agent responses stream token-by-token to the UI via SSE |
| **Collaborative Learning** | Multiple students work together in real-time with agent moderation |
| **Live Class Intelligence** | During WebRTC classes, the Notebook LLM agent analyzes content in real-time |
| **Agent Notifications** | Agents push real-time notifications for revision reminders, achievement alerts, suggestions |
| **Live Dashboard Updates** | Educator dashboards update in real-time as students progress |

---

## **IX. Search & Agentic Retrieval Layer** <a id="ix-search"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Reasoning-Based Retrieval** | **PageIndex (MIT, OSS, self-hosted)** | Vectorless, reasoning-based document retrieval — builds hierarchical tree indexes from documents and uses LLM reasoning for human-like navigation. 98.7% accuracy on professional benchmarks. No vector DB needed, no chunking, fully explainable |
| **Vector Search** | **Qdrant (OSS, self-hosted) + pgvector** | Semantic similarity search for cross-document queries — both fully free, self-hosted, unlimited |
| **Full-Text Search** | **Meilisearch** | Typo-tolerant, lightning-fast keyword search with faceting and filtering |
| **Knowledge Indexing** | **LlamaIndex** | Connect, index, and query any data source — PDFs, web, APIs, databases |
| **Hybrid Fusion** | **Custom Agentic Fusion Ranker** | Agent-orchestrated fusion: PageIndex reasoning results + Qdrant vector results + Meilisearch keyword results + Web results — merged by relevance |
| **Reranking** | **FlashRank (OSS) / Cross-Encoder (HuggingFace, self-hosted)** | Re-order search results by actual relevance — fully free, self-hosted, no API costs |
| **Web Search** | **SearXNG (OSS, self-hosted) + Brave Search API (free tier: 2K/mo)** | Real-time web search for up-to-date information and research — SearXNG is fully free meta-search, Brave free tier as backup |

### Agentic Search Pipeline

```
User Query → Agent Query Planner (decides retrieval strategy)
  │
  ├── Document Query? → PageIndex Tree Search (reasoning-based)
  │     └── Tree Index → LLM Reasoning → Exact Sections → Cited Pages
  │
  ├── Cross-Document Query? → Vector Search (Qdrant) → Top 20 semantic matches
  │
  ├── Keyword/Factual? → Meilisearch → Top 20 exact matches
  │
  └── Current Events? → Web Search (SearXNG) → Top 10 fresh results
           │
           ▼
    Agentic Fusion (Agent merges + deduplicates + evaluates)
           │
           ▼
    Reranker (FlashRank) → Top 10 Most Relevant
           │
           ▼
    Self-Evaluation (Agent checks: is this sufficient?)
           │
       ┌───┴───┐
     Yes       No → Refine query → Re-retrieve
       │
       ▼
    Context Assembly → LLM with Sources → Cited Response
```

---

## **X. AR/VR & Immersive Experience Layer** <a id="x-ar-vr"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **3D Engine (Web)** | **React Three Fiber + Three.js** | React-native 3D rendering in the browser — agent-controllable 3D scenes |
| **Physics Engine** | **Rapier (WASM) + Cannon.js** | Realistic physics simulations for science education |
| **WebXR** | **WebXR API + A-Frame** | Cross-device AR/VR experiences without app installation |
| **Spatial Audio** | **Web Audio API + Resonance Audio** | 3D positional audio for immersive environments |
| **Game Engine (Future)** | **Unity (WebGL Export) / Unreal (Pixel Streaming)** | AAA-quality immersive experiences for advanced simulations |
| **Hand Tracking** | **MediaPipe + WebXR Hand Input** | Gesture-based interaction in AR/VR environments |
| **LiDAR Integration** | **WebXR + ARKit/ARCore** | Room-scale AR experiences using device sensors |

### AR/VR Use Cases

| Application | Description |
|-------------|-------------|
| **Virtual Labs** | Chemistry, physics, biology experiments in full 3D — safe, repeatable, agent-guided |
| **Historical Walkthroughs** | Walk through ancient civilizations, historical events in AR |
| **Molecular Visualization** | 3D molecular structures with agent-narrated explanations |
| **Holographic Lectures** | Future: 3D holographic projections of tutors and presentations |
| **Architectural Design** | Engineering and architecture students build in 3D with agent feedback |
| **Astronomical Exploration** | Navigate the cosmos — planets, stars, black holes in immersive VR |

---

## **XI. Infrastructure & Deployment Layer** <a id="xi-infrastructure"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Containerization** | **Docker** | Every service, every agent, every tool runs in its own container — isolated, reproducible, agent-deployable |
| **Orchestration** | **K3s (lightweight K8s, fully free)** | Lightweight, production-grade Kubernetes that runs on a single node or cluster — perfect for MVP, scales to full K8s later |
| **Cloud Provider** | **Oracle Cloud Free Tier + Railway/Fly.io (free tiers)** | Oracle Cloud Always Free: 4 ARM Ampere cores, 24GB RAM, 200GB storage — enough to host the MVP. Railway: $5/mo free credit. Fly.io: 3 shared VMs free |
| **Secondary Cloud** | **Render / Coolify (OSS, self-hosted PaaS)** | Render: free tier for web services. Coolify: fully open-source self-hosted PaaS (like Vercel/Heroku) on your own server |
| **CDN** | **Cloudflare** | Global edge caching, DDoS protection, Workers for edge compute |
| **IaC** | **Terraform (OSS) + Pulumi (free for individuals)** | Infrastructure as Code — agents can provision and modify infrastructure programmatically, both have free tiers |
| **CI/CD** | **GitHub Actions + ArgoCD** | Automated build, test, deploy pipelines — agents can trigger deployments |
| **GitOps** | **ArgoCD + Flux** | Git as single source of truth for deployments — agents commit changes, ArgoCD deploys |
| **Service Mesh** | **Istio / Linkerd (Future)** | Service-to-service communication with mTLS, observability, traffic management |
| **Secrets Management** | **HashiCorp Vault** | Secure storage and rotation of API keys, credentials, certificates |
| **DNS & Domains** | **Cloudflare DNS** | Fast, reliable DNS with programmatic API for agent-managed domains |

### Infrastructure Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   CLOUDFLARE CDN/WAF                      │
│            Global Edge · DDoS Protection · Cache          │
├──────────────────────────────────────────────────────────┤
│                                                           │
│  ┌────────────────────────────────────────────────────┐  │
│  │              KUBERNETES CLUSTER (GKE)              │  │
│  │                                                     │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │  │
│  │  │ Frontend │  │ Backend  │  │ Agent Orchestrator│ │  │
│  │  │ (Next.js)│  │ (FastAPI)│  │ (LangGraph)       │ │  │
│  │  │ Pod × 3  │  │ Pod × 5  │  │ Pod × 10          │ │  │
│  │  └──────────┘  └──────────┘  └──────────────────┘ │  │
│  │                                                     │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │  │
│  │  │ Redis    │  │PostgreSQL│  │ Job Workers       │ │  │
│  │  │ Cluster  │  │ HA       │  │ (Celery)          │ │  │
│  │  └──────────┘  └──────────┘  └──────────────────┘ │  │
│  │                                                     │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │  │
│  │  │ vLLM     │  │ LiveKit  │  │ Monitoring        │ │  │
│  │  │ (GPU     │  │ (WebRTC) │  │ (Prometheus +     │ │  │
│  │  │  Nodes)  │  │          │  │  Grafana)          │ │  │
│  │  └──────────┘  └──────────┘  └──────────────────┘ │  │
│  └────────────────────────────────────────────────────┘  │
│                                                           │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │   Qdrant     │  │  MinIO (S3)  │  │ Vault         │  │
│  │   (Vectors)  │  │  Object Store│  │ (Secrets)     │  │
│  └──────────────┘  └──────────────┘  └───────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### Agent-Controlled Infrastructure

| Capability | Description |
|------------|-------------|
| **Auto-Scaling** | Agents monitor load and trigger K3s/K8s scaling to adjust services |
| **Deployment** | Agents can trigger CI/CD pipelines via GitHub Actions API — deploy new versions |
| **Rollback** | Agents can instantly roll back to a previous deployment if metrics degrade |
| **Resource Provisioning** | Agents can create new services, databases, or queues via Terraform/Pulumi |
| **Cost Optimization** | Infrastructure agents monitor cloud spend and right-size resources |
| **Disaster Recovery** | Automated failover and recovery orchestrated by infrastructure agents |

---

## **XII. Security, Auth & Access Control Layer** <a id="xii-security"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Authentication** | **NextAuth.js (Auth.js)** | Social logins, magic links, MFA — fully open-source, self-hosted, zero cost, with agent-accessible session management |
| **Authorization** | **CASL + Custom RBAC/ABAC** | Role-Based + Attribute-Based Access Control — agents respect permissions at every layer |
| **API Security** | **OAuth 2.0 + JWT + API Keys** | Standard token-based auth for all API endpoints including agent APIs |
| **Secrets** | **HashiCorp Vault** | Centralized secrets management with auto-rotation |
| **Encryption** | **AES-256 (at rest) + TLS 1.3 (in transit)** | All data encrypted — agent communications are encrypted end-to-end |
| **Input Validation** | **Pydantic + Zod** | Every input — from user and from agents — is validated against strict schemas |
| **Rate Limiting** | **Redis-based + Traefik** | Protects against abuse — separate limits for users, agents, and API consumers |
| **Audit Logging** | **Structured logging + Event Store** | Every action by every user and agent is logged with full context |
| **Content Safety** | **Guardrails AI + NeMo** | Filter harmful, inappropriate, or inaccurate content in agent outputs |

### Agent Security Model

| Principle | Implementation |
|-----------|---------------|
| **Least Privilege** | Each agent has only the permissions it needs — defined in its agent config |
| **Sandboxed Execution** | Agent code and tool calls run in isolated containers |
| **Audit Trail** | Every agent action is logged with the agent ID, timestamp, input, output, and decision chain |
| **Human-in-the-Loop** | Critical actions (delete data, modify users, deploy code) require human approval |
| **Rate Limiting** | Agents have their own rate limits to prevent runaway loops |
| **Kill Switch** | Any agent can be instantly deactivated via the Agentic Control Plane |

---

## **XIII. Monitoring, Observability & Agent Debugging** <a id="xiii-monitoring"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Metrics** | **Prometheus + Grafana** | System metrics, custom agent metrics, learning analytics dashboards |
| **Logging** | **Loki + Structured JSON Logs** | Centralized log aggregation with search and correlation |
| **Tracing** | **OpenTelemetry + Jaeger** | Distributed tracing across all services — trace a request from frontend to LLM and back |
| **Agent Tracing** | **Langfuse (OSS, self-hosted)** | Full visibility into agent chains: every LLM call, tool use, decision, and output — fully open-source, unlimited traces, zero cost |
| **Error Tracking** | **Sentry** | Real-time error detection, grouping, and alerting with full stack traces |
| **Uptime Monitoring** | **Uptime Kuma (OSS, self-hosted)** | Endpoint health checks with incident management — fully open-source, beautiful dashboard, zero cost |
| **Cost Tracking** | **Custom + LLM Provider Dashboards** | Track LLM API costs per agent, per user, per feature — optimize spend |
| **Alerting** | **Grafana Alerting + Alertmanager (OSS)** | Automated alerts for anomalies, errors, cost spikes, performance degradation — fully free, open-source |

### Agent Debugging Dashboard

| Feature | Description |
|---------|-------------|
| **Trace Viewer** | Step-by-step visualization of every agent decision, tool call, and LLM interaction |
| **Token Usage** | Per-agent, per-user, per-session token consumption tracking |
| **Latency Profiling** | Breakdown of where time is spent: LLM inference, tool execution, data retrieval |
| **Success Rate** | Track agent task completion rates, error rates, hallucination rates |
| **A/B Comparison** | Compare two agent versions side by side on the same tasks |
| **Replay Mode** | Replay any agent session for debugging or training |

---

## **XIV. Development Workflow & Tooling** <a id="xiv-dev-workflow"></a>

### Core Technology

| Component | Technology | Why |
|-----------|-----------|-----|
| **Monorepo** | **Turborepo** | Unified codebase with incremental builds — shared types, configs, and utilities across frontend, backend, and agents |
| **Package Manager** | **pnpm** | Fast, disk-efficient package management with strict dependency resolution |
| **Backend Package** | **uv (Python)** | Blazing-fast Python package management with lockfile support |
| **Linting** | **ESLint + Biome (JS/TS) + Ruff (Python)** | Fast, consistent code quality enforcement |
| **Formatting** | **Prettier + Biome (JS/TS) + Ruff (Python)** | Consistent code formatting across the entire codebase |
| **Type Checking** | **TypeScript (Frontend) + Pyright (Backend)** | End-to-end type safety |
| **Testing** | **Vitest (Frontend) + Pytest (Backend)** | Fast, modern testing frameworks with excellent DX |
| **E2E Testing** | **Playwright** | Cross-browser end-to-end testing with agent workflow automation |
| **API Testing** | **Bruno / Hoppscotch** | API testing and documentation — agents can run API tests |
| **Database Migrations** | **Alembic (Python) + Drizzle Kit (TypeScript)** | Version-controlled schema migrations |
| **Version Control** | **Git + GitHub** | Source control with branch protection, PR reviews, and CI/CD integration |
| **Documentation** | **Nextra / Docusaurus (OSS)** | Beautiful, searchable documentation with API reference auto-generation — fully open-source, zero cost |
| **Design System** | **Storybook** | Component library with visual testing — agents can reference component APIs |

### Repository Structure

```
the-inevitable/
├── apps/
│   ├── web/                    # Next.js 15 frontend
│   │   ├── app/                # App Router pages & layouts
│   │   ├── components/         # Registered UI components
│   │   ├── hooks/              # Custom React hooks
│   │   ├── stores/             # Zustand stores (agent-writable)
│   │   ├── lib/                # Utility functions
│   │   └── sdui/               # Server-Driven UI engine
│   │
│   ├── api/                    # FastAPI backend
│   │   ├── routes/             # API endpoints
│   │   ├── services/           # Business logic
│   │   ├── models/             # Pydantic/SQLAlchemy models
│   │   ├── middleware/         # Agent hook middleware
│   │   └── plugins/            # Plugin endpoints
│   │
│   └── docs/                   # Documentation site
│
├── packages/
│   ├── agents/                 # Agent definitions & orchestration
│   │   ├── definitions/        # YAML agent blueprints
│   │   ├── tools/              # MCP tool implementations
│   │   ├── memory/             # Memory system
│   │   ├── guardrails/         # Safety & validation rules
│   │   └── factory/            # Agent Factory SDK
│   │
│   ├── acp/                    # Agentic Control Plane
│   │   ├── registry/           # Component & tool registries
│   │   ├── event-bus/          # Event system
│   │   ├── config-store/       # Configuration management
│   │   ├── feature-flags/      # Feature flag engine
│   │   └── interceptors/       # Action interceptors
│   │
│   ├── shared/                 # Shared types, utils, constants
│   │   ├── types/              # TypeScript + Python shared types
│   │   ├── schemas/            # Zod + Pydantic shared schemas
│   │   └── constants/         # Shared constants
│   │
│   └── ui/                     # Component library (shadcn/ui)
│       ├── primitives/         # Base components
│       ├── composites/         # Composed components
│       └── templates/          # Page templates
│
├── infrastructure/
│   ├── terraform/              # IaC for cloud resources
│   ├── kubernetes/             # K8s manifests & Helm charts
│   ├── docker/                 # Dockerfiles
│   └── scripts/                # Deployment & utility scripts
│
├── tests/
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   ├── e2e/                    # End-to-end tests (Playwright)
│   └── agent-eval/             # Agent evaluation suites
│
├── turbo.json                  # Turborepo configuration
├── pnpm-workspace.yaml         # pnpm workspace config
├── docker-compose.yml          # Local development stack
└── .github/workflows/          # CI/CD pipelines
```

---

## **XV. Technology Summary Matrix** <a id="xv-summary-matrix"></a>

### Complete Stack at a Glance

| Layer | Primary Technology | Secondary/Backup | Agent Control Level |
|-------|-------------------|------------------|-------------------|
| **Frontend** | Next.js 15 + TypeScript | — | Full (SDUI + Registry) |
| **UI Components** | shadcn/ui + Radix UI | — | Full (Registry + Hot-Swap) |
| **Styling** | Tailwind CSS 4 | — | Full (Programmatic Classes) |
| **State Management** | Zustand + TanStack Query | — | Full (Agent-Writable Stores) |
| **Forms** | React Hook Form + Zod | — | Full (Schema-Driven) |
| **Code Editor** | Monaco Editor | — | Full (Extension API) |
| **Rich Text** | Tiptap (ProseMirror) | — | Full (Schema + API) |
| **3D/WebGL** | React Three Fiber | Three.js direct | Full (Scene Graph API) |
| **Backend Framework** | FastAPI (Python) | — | Full (Middleware Hooks) |
| **API Layer** | REST + GraphQL + gRPC | — | Full (Schema Discovery) |
| **GraphQL** | Strawberry GraphQL | — | Full (Dynamic Queries) |
| **Task Queue** | Celery + Redis | — | Full (Programmatic Tasks) |
| **Agent Orchestration** | LangGraph | — | Full (State Machine Control) |
| **Agent Modeling** | PydanticAI | — | Full (Typed Outputs) |
| **Agent-to-Agent** | A2A Protocol | Custom gRPC | Full (Discovery + Delegation) |
| **Tool Protocol** | MCP | — | Full (Universal Tool Access) |
| **Agent Memory** | Mem0 | Custom Redis/PG | Full (Persistent Context) |
| **Prompt Engineering** | DSPy + Custom DSP | — | Full (Programmatic Optimization) |
| **Guardrails** | Guardrails AI + NeMo | — | Full (Rules Engine) |
| **Primary LLM** | Gemini 2.5 Pro/Flash | Claude, GPT-4o | Full (Model Router) |
| **Open-Source LLMs** | Llama 4 + Mistral + Qwen 3 | — | Full (Self-Hosted vLLM) |
| **Model Serving** | vLLM + TensorRT-LLM | — | Full (Scaling + Routing) |
| **Model Router** | LiteLLM | — | Full (Fallback + Load Balance) |
| **Embeddings** | Gemini + HuggingFace (OSS) | — | Full (Multi-Provider) |
| **Speech-to-Text** | Whisper (self-hosted) | — | Full (Streaming + Batch) |
| **Text-to-Speech** | Piper TTS (OSS) + Edge TTS | Google Cloud TTS (free tier) | Full (Voice Selection) |
| **Image Generation** | Gemini Imagen + SD | — | Full (Prompt-Driven) |
| **Math/Reasoning** | WolframAlpha + Gemini | — | Full (API Access) |
| **Primary Database** | PostgreSQL 16 + pgvector | — | Full (Agent Migrations) |
| **Cache** | Redis 7 (Cluster) | — | Full (Agent State) |
| **Vector DB** | Qdrant (OSS, self-hosted) | pgvector (built-in PG) | Full (Index Management) |
| **Graph DB** | Neo4j | — | Full (Knowledge Graphs) |
| **Object Storage** | MinIO (S3-compatible) | GCS | Full (Programmatic CRUD) |
| **Search** | Meilisearch | Elasticsearch | Full (Index + Query) |
| **Knowledge Index** | LlamaIndex | — | Full (Multi-Source Agentic RAG) |
| **Reasoning-Based Retrieval** | PageIndex (MIT, OSS) | — | Full (Tree Index + Reasoning Search) |
| **Backend-as-a-Service** | InsForge (OSS) | — | Full (Postgres + Auth + Storage + Realtime + Functions via MCP) |
| **Reranking** | FlashRank (OSS) | Cross-Encoder (HF) | Full (Relevance Tuning) |
| **WebSocket** | Socket.IO | — | Full (Real-Time Push) |
| **Video/Audio** | WebRTC + LiveKit | — | Full (SFU Control) |
| **SSE** | FastAPI SSE | — | Full (Streaming) |
| **Message Broker** | NATS / Kafka | — | Full (Pub/Sub) |
| **AR/VR** | React Three Fiber + WebXR | A-Frame | Full (Scene + Interaction) |
| **Physics Sim** | Rapier (WASM) | Cannon.js | Full (Simulation Params) |
| **Containers** | Docker | — | Full (Build + Deploy) |
| **Orchestration** | K3s (lightweight K8s) | Docker Compose | Full (Scale + Deploy) |
| **Cloud** | Oracle Cloud Free + Railway/Fly.io | Coolify (OSS PaaS) | Full (IaC) |
| **CDN/WAF** | Cloudflare | — | Full (Cache + Rules) |
| **IaC** | Terraform + Pulumi | — | Full (Provisioning) |
| **CI/CD** | GitHub Actions + ArgoCD | — | Full (Pipeline Trigger) |
| **GitOps** | ArgoCD | Flux | Full (Git-Driven Deploy) |
| **Auth** | NextAuth.js (Auth.js) | — | Full (Session Mgmt) |
| **Authorization** | CASL + RBAC/ABAC | — | Full (Permission Rules) |
| **Secrets** | HashiCorp Vault | — | Full (Rotation API) |
| **Monitoring** | Prometheus + Grafana | — | Full (Metrics + Alerts) |
| **Logging** | Loki | — | Full (Query + Filter) |
| **Tracing** | OpenTelemetry + Jaeger | — | Full (Distributed Traces) |
| **Agent Tracing** | Langfuse (OSS, self-hosted) | — | Full (LLM Traces) |
| **Error Tracking** | Sentry | — | Full (Error + Context) |
| **Monorepo** | Turborepo | — | — |
| **Package Mgmt (JS)** | pnpm | — | — |
| **Package Mgmt (Py)** | uv | — | — |
| **Testing (JS)** | Vitest + Playwright | — | Full (Agent-Driven Tests) |
| **Testing (Py)** | Pytest | — | Full (Agent-Driven Tests) |
| **Documentation** | Nextra / Docusaurus (OSS) | — | Full (Auto-Generated) |

---

## **XVI. Architecture Diagrams** <a id="xvi-diagrams"></a>

### Full System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                    THE INEVITABLE                                        │
│                              Agentic-First Architecture                                  │
│                                                                                          │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │
│  │                          AGENTIC CONTROL PLANE (ACP)                                │  │
│  │  Component Registry · Event Bus · Config Store · Agent Factory · Feature Flags      │  │
│  │  Action Interceptors · Plugin System · Tool Registry (MCP) · A2A Protocol           │  │
│  └────────────────────────────────────┬────────────────────────────────────────────────┘  │
│                                       │                                                   │
│  ┌────────────────────┐  ┌───────────┴──────────────┐  ┌──────────────────────────┐     │
│  │   FRONTEND LAYER   │  │  AGENT ORCHESTRATION     │  │     AI/ML SERVICES       │     │
│  │                     │  │                          │  │                          │     │
│  │  Next.js 15         │  │  LangGraph (Orchestrator)│  │  Gemini 2.5 Pro/Flash    │     │
│  │  TypeScript         │  │  PydanticAI (Models)     │  │  Claude Sonnet/Opus      │     │
│  │  shadcn/ui + Radix  │  │  MCP (Tools)             │  │  GPT-4o / o3             │     │
│  │  Tailwind CSS 4     │  │  A2A (Communication)     │  │  Llama 4 / Mistral       │     │
│  │  Zustand            │  │  DSPy (Prompts)          │  │  WolframAlpha            │     │
│  │  Monaco Editor      │  │  Mem0 (Memory)           │  │  Piper TTS (OSS)         │     │
│  │  React Three Fiber  │  │  Guardrails AI (Safety)  │  │  vLLM (Self-Hosted)      │     │
│  │  SDUI Engine        │  │  18+ Specialized Agents  │  │  LiteLLM (Router)        │     │
│  │  Socket.IO Client   │  │  Agent Factory           │  │  Langfuse (Agent Trace)  │     │
│  └────────┬───────────┘  └───────────┬──────────────┘  └──────────┬───────────────┘     │
│           │                          │                             │                      │
│  ┌────────┴───────────┐  ┌───────────┴──────────────┐  ┌──────────┴───────────────┐     │
│  │   BACKEND LAYER    │  │      DATA LAYER          │  │    REAL-TIME LAYER       │     │
│  │                     │  │                          │  │                          │     │
│  │  FastAPI (Python)   │  │  PostgreSQL 16 + pgvector│  │  Socket.IO Server        │     │
│  │  InsForge (BaaS)    │  │  Redis 7 (Cluster)       │  │  WebRTC + LiveKit (OSS)   │     │
│  │  Strawberry GraphQL │  │  Qdrant (Vectors, OSS)   │  │  FastAPI SSE             │     │
│  │  REST + gRPC        │  │  Neo4j (Knowledge Graph) │  │  InsForge Realtime       │     │
│  │  Celery (Tasks)     │  │  MinIO (Object Store)    │  │  NATS / Kafka            │     │
│  │  Traefik (Gateway)  │  │  Meilisearch (Full-Text) │  │  Redis Pub/Sub           │     │
│  └────────────────────┘  │  PageIndex (Reasoning RAG)│  └──────────────────────────┘     │
│                           │  LlamaIndex (Agentic RAG)│                                    │
│                           └──────────────────────────┘                                    │
│                                                                                          │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │
│  │                           INFRASTRUCTURE LAYER                                      │  │
│  │  Docker · K3s · Terraform · GitHub Actions · ArgoCD · Cloudflare               │  │
│  │  Vault · Prometheus · Grafana · Loki · Sentry · Langfuse                        │  │
│  └─────────────────────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### Agent Control Flow — "Change Any Button"

```
1. Agent Decision: "Change the 'Start Quiz' button to show countdown timer"
   │
2. Agent calls ACP Component Registry API
   │  POST /acp/components/btn-start-quiz/update
   │  { "text": "Starting in {countdown}s", "variant": "pulse", "onClick": "startWithDelay" }
   │
3. ACP validates the change against the component's schema
   │
4. ACP publishes event: "component.updated.btn-start-quiz"
   │
5. Frontend receives event via WebSocket
   │
6. Component Registry triggers re-render with new props
   │
7. Button updates on screen in real-time — NO page reload, NO redeployment
   │
8. Change is versioned in ACP history — can be rolled back instantly
```

### Agent Spawning Flow — "Build an Agent in Seconds"

```
1. User/System: "I need an agent to help with organic chemistry"
   │
2. Agent Factory receives request
   │
3. Selects template: "subject_tutor"
   │
4. Injects configuration:
   │  - System prompt: chemistry-specific + Socratic method
   │  - Tools: knowledge_search, molecule_visualizer, equation_balancer
   │  - Memory: persistent, linked to user profile
   │  - Guardrails: factual_chemistry, age_appropriate
   │
5. Agent registered in Agent Registry
   │
6. Agent available via A2A protocol for other agents to discover
   │
7. Agent starts serving requests — total time: < 5 seconds
```

---

## **XVII. Future-Proofing & Extensibility Strategy** <a id="xvii-future-proofing"></a>

### How This Architecture Future-Proofs The Inevitable

| Future Need | How the Architecture Handles It |
|-------------|--------------------------------|
| **New LLM Providers** | LiteLLM router — add any new model with a config change, zero code changes |
| **New UI Framework** | SDUI engine is framework-agnostic — the JSON component trees work with any renderer |
| **New Database** | Data access layer abstraction — swap databases without changing business logic |
| **New Agent Capabilities** | MCP tool registry — add new tools and agents discover them automatically |
| **Scale to Millions** | Kubernetes auto-scaling + serverless components — horizontal scaling at every layer |
| **New Education Domains** | Agent Factory + Domain LLM fine-tuning — new subjects in days, not months |
| **Mobile App** | Next.js + React Native shared logic — or expose APIs for native apps |
| **Desktop App** | Electron/Tauri wrapper around the web app — or native apps consuming the APIs |
| **Offline Mode** | Service Workers + IndexedDB + local model inference (WebLLM) |
| **Multi-Language** | i18n at every layer — content, UI, agent prompts — all dynamically switchable |
| **Custom Hardware** | APIs are hardware-agnostic — any device that can make HTTP/WebSocket calls integrates |
| **Government/Enterprise** | Self-hosted deployment option — the entire stack runs on-premise via Docker/K8s |
| **White-Label** | Theme engine + SDUI + config store — completely rebrandable without code changes |
| **Regulatory Compliance** | Audit logging + data residency + encryption — built-in compliance capabilities |

### The Stack Evolution Path

```
Phase 1 (MVP):    Next.js + FastAPI + Gemini + PostgreSQL + Redis + 6 Core Agents
Phase 2 (Beta):   + LangGraph + PydanticAI + Pinecone + MCP Tools + 12 Agents + SDUI
Phase 3 (Launch): + Full ACP + Agent Factory + A2A + Multi-Model + 18+ Agents + AR/VR
Phase 4 (Scale):  + Kubernetes + vLLM + Domain LLMs + Neo4j + Kafka + Global CDN
Phase 5 (Future): + Custom OS + Holographic UI + Neuromorphic Computing + AGI Integration
```

---

---

## **XVIII. Free-Tier & Zero-Cost Production Guide** <a id="xviii-free-tier-guide"></a>

> *Every single technology in this stack is either fully open-source or has a free tier sufficient to build, integrate, and deploy to production at zero cost.*

### Complete Cost Audit — Every Technology Verified

#### Tier 1: Fully Open-Source & Free Forever (Self-Hosted)

These cost $0 forever. No limits. No subscriptions. No vendor lock-in.

| Technology | License | Category |
|-----------|---------|----------|
| **Next.js 15** | MIT | Frontend Framework |
| **TypeScript** | Apache 2.0 | Language |
| **shadcn/ui + Radix UI** | MIT | UI Components |
| **Tailwind CSS 4** | MIT | Styling |
| **Zustand** | MIT | State Management |
| **TanStack Query** | MIT | Server State |
| **React Hook Form** | MIT | Forms |
| **Zod** | MIT | Validation |
| **Framer Motion** | MIT | Animation |
| **Tiptap (Community)** | MIT | Rich Text Editor |
| **Monaco Editor** | MIT | Code Editor |
| **D3.js + Recharts + Visx** | MIT/ISC | Data Visualization |
| **react-pdf + PDF.js** | Apache 2.0 | PDF Rendering |
| **Socket.IO** | MIT | WebSocket |
| **React Three Fiber + Three.js** | MIT | 3D/WebGL |
| **FastAPI** | MIT | Backend Framework |
| **Strawberry GraphQL** | MIT | GraphQL |
| **gRPC** | Apache 2.0 | RPC |
| **Celery** | BSD | Task Queue |
| **APScheduler** | MIT | Job Scheduler |
| **Traefik** | MIT | API Gateway |
| **LangGraph** | MIT | Agent Orchestration |
| **PydanticAI** | MIT | Agent Modeling |
| **MCP** | Open Standard | Tool Protocol |
| **A2A** | Open Standard | Agent Protocol |
| **DSPy** | MIT | Prompt Optimization |
| **Mem0 (OSS)** | Apache 2.0 | Agent Memory |
| **Guardrails AI** | Apache 2.0 | Input/Output Guards |
| **NeMo Guardrails** | Apache 2.0 | Content Safety |
| **Ragas** | Apache 2.0 | Agent Evaluation |
| **DeepEval** | Apache 2.0 | Agent Evaluation |
| **Langfuse (OSS)** | MIT | Agent Tracing |
| **LiteLLM** | MIT | Model Router |
| **LlamaIndex** | MIT | Knowledge Indexing |
| **Whisper** | MIT | Speech-to-Text |
| **Piper TTS** | MIT | Text-to-Speech |
| **Stable Diffusion** | CreativeML | Image Generation |
| **Llama 4 / Mistral / Qwen 3** | Open Weights | Open-Source LLMs |
| **vLLM** | Apache 2.0 | Model Serving |
| **Axolotl + Unsloth** | Apache 2.0 | Fine-Tuning |
| **FlashRank** | Apache 2.0 | Reranking |
| **PageIndex** | MIT | Reasoning-Based Retrieval |
| **InsForge** | Open Source | Backend-as-a-Service (Agentic) |
| **PostgreSQL 16 + pgvector** | PostgreSQL License | Database |
| **SQLAlchemy + Alembic** | MIT | ORM + Migrations |
| **Redis 7** | BSD | Cache + Pub/Sub |
| **Qdrant** | Apache 2.0 | Vector Database |
| **Neo4j Community** | GPLv3 | Graph Database |
| **TimescaleDB** | Apache 2.0 | Time-Series |
| **MinIO** | AGPLv3 | Object Storage (S3) |
| **Meilisearch** | MIT | Full-Text Search |
| **NATS** | Apache 2.0 | Message Broker |
| **LiveKit (OSS)** | Apache 2.0 | WebRTC SFU |
| **Docker** | Apache 2.0 | Containers |
| **K3s** | Apache 2.0 | Lightweight Kubernetes |
| **Terraform** | MPL 2.0 | Infrastructure as Code |
| **ArgoCD** | Apache 2.0 | GitOps |
| **Prometheus** | Apache 2.0 | Metrics |
| **Grafana (OSS)** | AGPLv3 | Dashboards |
| **Loki** | AGPLv3 | Logging |
| **Jaeger** | Apache 2.0 | Distributed Tracing |
| **OpenTelemetry** | Apache 2.0 | Observability |
| **Uptime Kuma** | MIT | Uptime Monitoring |
| **HashiCorp Vault (OSS)** | MPL 2.0 | Secrets Management |
| **NextAuth.js (Auth.js)** | ISC | Authentication |
| **CASL** | MIT | Authorization |
| **Turborepo** | MIT | Monorepo |
| **pnpm** | MIT | Package Manager (JS) |
| **uv** | MIT/Apache 2.0 | Package Manager (Python) |
| **ESLint + Biome + Ruff** | MIT | Linting |
| **Vitest + Pytest** | MIT | Testing |
| **Playwright** | Apache 2.0 | E2E Testing |
| **Nextra / Docusaurus** | MIT | Documentation |
| **Storybook** | MIT | Design System |
| **Rapier + Cannon.js** | Apache 2.0 / MIT | Physics Engine |
| **A-Frame + WebXR** | MIT | AR/VR |
| **MediaPipe** | Apache 2.0 | Hand Tracking |
| **SearXNG** | AGPLv3 | Web Search (Meta) |
| **PageIndex** | MIT | Reasoning-Based RAG (Vectorless) |
| **InsForge** | Open Source | Backend-as-a-Service (Agentic) |
| **Coolify** | Apache 2.0 | Self-Hosted PaaS |
| **Unstructured (OSS Library)** | Apache 2.0 | Document Parsing |
| **HuggingFace sentence-transformers** | Apache 2.0 | Embeddings |

#### Tier 2: Free Tiers — Generous Enough for MVP & Early Production

These have free tiers that comfortably cover development through early production (thousands of users).

| Technology | Free Tier Details | When You'd Need to Pay |
|-----------|------------------|----------------------|
| **Google Gemini API** | Gemini Flash: 15 RPM free. Gemini Pro: free tier with rate limits. 1M+ token context. | >1,500 requests/day or need higher rate limits |
| **Edge TTS (Microsoft)** | Unlimited (free API, no key required) | Never — it's a free service |
| **Google Cloud TTS** | 4M characters/month (Standard), 1M chars/month (WaveNet) | >4M chars/month |
| **Cloudflare** | CDN, DNS, WAF, Workers (100K requests/day), Pages, R2 (10GB) | Heavy traffic beyond free Worker limits |
| **GitHub + GitHub Actions** | Unlimited repos, 2,000 CI/CD minutes/month, Actions free for public repos | >2K private CI minutes/month |
| **Sentry** | 5,000 errors/month, 1 team member | >5K errors/month |
| **MongoDB Atlas** | 512MB storage, shared cluster | >512MB |
| **Oracle Cloud Always Free** | **4 ARM Ampere cores, 24GB RAM, 200GB block storage, 10TB outbound/month** — permanently free | If you need more than 4 cores/24GB RAM |
| **Railway** | $5/month free credit (enough for small services) | >$5/month usage |
| **Fly.io** | 3 shared-cpu-1x VMs, 3GB persistent volume, 160GB outbound | >3 VMs |
| **Render** | Free web services (spin down after inactivity) | Always-on services |
| **Vercel** | Free tier: hobby plan for Next.js hosting | Commercial use at scale |
| **Brave Search API** | 2,000 queries/month free | >2K searches/month |
| **WolframAlpha API** | 2,000 calls/month (Short Answers API) | >2K calls/month — supplement with SymPy (free) |
| **Pulumi** | Free for individual use | Team/enterprise features |
| **Uptime Kuma** | Fully free (self-hosted) | Never |
| **Qdrant Cloud** | 1GB free cluster (if you don't want to self-host) | >1GB vectors |
| **Grafana Cloud** | 10K metrics, 50GB logs, 50GB traces free | Enterprise features |

#### Tier 3: Paid But Optional — User-Provided API Keys

These are **not required** but can be enabled by users who bring their own API keys (already designed into the platform via API Key Management).

| Technology | Role | Free Alternative Already in Stack |
|-----------|------|----------------------------------|
| **OpenAI GPT-4o / o3** | Secondary coding/structured output LLM | Gemini (free tier) + Open-source models (Llama/Mistral) |
| **Anthropic Claude** | Secondary analysis/writing LLM | Gemini (free tier) + Open-source models |
| **OpenAI Embeddings** | Alternative embedding provider | Gemini Embeddings (free) + HuggingFace (self-hosted, free) |

### Zero-Cost Production Deployment Strategy

```
┌──────────────────────────────────────────────────────────────┐
│              ZERO-COST PRODUCTION ARCHITECTURE                │
│                                                               │
│  Frontend:  Vercel Free / Cloudflare Pages (free)            │
│  Backend:   Railway ($5 credit) / Oracle Cloud Free (24GB!)  │
│  Database:  PostgreSQL on Oracle Cloud Free                   │
│  Cache:     Redis on Oracle Cloud Free                        │
│  Vectors:   Qdrant self-hosted on Oracle Cloud Free           │
│  Agentic RAG: PageIndex (reasoning) + Qdrant (vector) hybrid │
│  BaaS:      InsForge (self-hosted, free)                      │
│  Files:     Cloudflare R2 (10GB free) / MinIO on Oracle      │
│  CDN:       Cloudflare (free tier)                            │
│  SSL:       Cloudflare (free) / Let's Encrypt (free)         │
│  DNS:       Cloudflare DNS (free)                             │
│  CI/CD:     GitHub Actions (2K min/month free)                │
│  Monitoring: Grafana Cloud Free + Uptime Kuma                 │
│  LLM:       Gemini Free Tier + Open-Source (Llama/Mistral)   │
│  Tracing:   Langfuse self-hosted on Oracle Cloud Free        │
│  Auth:      NextAuth.js (self-hosted, free)                   │
│  Search:    Meilisearch + SearXNG (self-hosted, free)        │
│  Retrieval: PageIndex (reasoning-based, self-hosted, free)   │
│                                                               │
│  TOTAL MONTHLY COST: $0                                       │
└──────────────────────────────────────────────────────────────┘
```

### Oracle Cloud Always Free — The MVP Powerhouse

Oracle Cloud's Always Free tier is extraordinary for a startup:

| Resource | Free Allocation |
|----------|----------------|
| **Compute** | 4 ARM Ampere A1 cores (shared across up to 4 VMs) |
| **Memory** | 24 GB RAM total |
| **Boot Volume** | 200 GB block storage |
| **Object Storage** | 20 GB |
| **Outbound Data** | 10 TB/month |
| **Load Balancer** | 1 flexible load balancer |
| **Databases** | 2 Autonomous Databases (20GB each) |
| **Monitoring** | 500M ingestion data points |

This single free tier can host: PostgreSQL, Redis, Qdrant, Meilisearch, FastAPI backend, InsForge, PageIndex, Langfuse, Uptime Kuma, MinIO — **all on free infrastructure**.

### Summary: Is Every Technology Free?

**Yes.** After this audit, every single technology in The Inevitable's stack falls into one of three categories:
1. **Fully open-source** — free forever, self-hosted, no limits
2. **Free tier** — generous enough for MVP through early production
3. **User-provided API keys** — optional premium models the user can bring themselves

**You are ready to build. Zero cost. Full stack. Full agentic control.**

---

**This tech stack is designed with one unwavering principle: agents are first-class citizens at every layer. Every button is agent-controllable. Every API is agent-callable. Every database is agent-queryable. Every configuration is agent-modifiable. Every new agent can be born in seconds. Every existing agent can be evolved, composed, or replaced without downtime. And every single technology is either fully open-source or free-tier — from development through production. This is not just a tech stack — it is a living, self-modifying, agentic operating system for education, built at zero cost.**

*— Suraj Kumar, The Inevitable*
