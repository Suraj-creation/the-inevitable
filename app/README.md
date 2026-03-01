# The Inevitable

> **Education Is About to Become Inevitable.**

An AI-powered agentic education platform for Indian students (CBSE, Class 1-12). Built with a multi-agent architecture where 16+ specialized AI agents collaborate through a Supervisor Agent to deliver deeply personalized learning experiences.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Next.js Frontend                      │
│              (React 19, Tailwind, Zustand)               │
└──────────────────────┬──────────────────────────────────┘
                       │ SSE / REST
┌──────────────────────▼──────────────────────────────────┐
│                   FastAPI Backend                         │
│   ┌─────────────────────────────────────────────────┐   │
│   │           Supervisor Agent (LangGraph)            │   │
│   │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐  │   │
│   │  │ToDo  │ │Explnr│ │Prctc │ │Revsn │ │Notes │  │   │
│   │  │Agent │ │Agent │ │Agent │ │Agent │ │Agent │  │   │
│   │  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘  │   │
│   └─────────────────────────────────────────────────┘   │
│   ┌──────────┐ ┌──────────┐ ┌──────────┐               │
│   │ LLM Svc  │ │ RAG Svc  │ │Progress  │               │
│   │(LiteLLM) │ │(Agentic) │ │(SM-2)    │               │
│   └──────────┘ └──────────┘ └──────────┘               │
└──────┬──────────┬──────────┬──────────┬─────────────────┘
       │          │          │          │
 ┌─────▼──┐ ┌────▼──┐ ┌────▼──┐ ┌────▼──┐
 │Postgres│ │Qdrant │ │Redis  │ │MinIO  │
 │pgvector│ │Vector │ │Cache  │ │Files  │
 └────────┘ └───────┘ └───────┘ └───────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS, Zustand |
| **Backend** | FastAPI, Python 3.12+, SQLAlchemy 2.0 (async), Pydantic v2 |
| **Agents** | LangGraph, LangChain, PydanticAI, LiteLLM |
| **LLMs** | Gemini 2.5 Pro/Flash (primary), Claude, GPT-4o (fallback) |
| **RAG** | Dual-path — PageIndex (tree reasoning) + Qdrant (vector search) |
| **Database** | PostgreSQL 16 + pgvector |
| **Cache** | Redis 7 |
| **Search** | Meilisearch |
| **Storage** | MinIO (S3-compatible) |
| **Tasks** | Celery + Redis |
| **Monorepo** | Turborepo + pnpm |

## Project Structure

```
app/
├── apps/
│   ├── api/                  # FastAPI backend
│   │   ├── alembic/          # Database migrations
│   │   ├── app/
│   │   │   ├── agents/       # Supervisor + 8 sub-agents
│   │   │   ├── core/         # Config, DB, security
│   │   │   ├── middleware/   # Auth, RBAC
│   │   │   ├── models/       # SQLAlchemy models
│   │   │   ├── routes/       # API endpoints (10 route files)
│   │   │   ├── schemas/      # Pydantic schemas
│   │   │   └── services/     # LLM, RAG, Progress, Session
│   │   ├── tests/
│   │   ├── Dockerfile
│   │   └── pyproject.toml
│   └── web/                  # Next.js frontend
│       ├── src/
│       │   ├── app/          # App Router pages
│       │   └── lib/          # API client, stores, utils
│       ├── Dockerfile
│       └── package.json
├── packages/                 # Shared packages
├── infrastructure/           # Terraform, K8s configs
├── docker-compose.yml
├── .env.example
├── package.json              # Monorepo root
└── turbo.json
```

## Getting Started

### Prerequisites

- **Python** 3.12+
- **Node.js** 20+
- **pnpm** 9+
- **Docker** & Docker Compose
- **Gemini API Key** — [Get one free](https://aistudio.google.com/apikey)

### 1. Clone & Configure

```bash
git clone <repo-url> the-inevitable
cd the-inevitable/app

# Copy environment template
cp .env.example .env

# Edit .env — at minimum set:
#   SECRET_KEY=<random-64-char-string>
#   GEMINI_API_KEY=<your-key>
```

### 2. Start Infrastructure (Docker)

```bash
# Start all services (PostgreSQL, Redis, Qdrant, Meilisearch, MinIO)
docker compose up -d postgres redis qdrant meilisearch minio

# Verify services are healthy
docker compose ps
```

### 3. Backend Setup

```bash
cd apps/api

# Create virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Frontend Setup

```bash
cd apps/web

# Install dependencies
pnpm install

# Start development server
pnpm dev
```

### 5. Full Stack (Docker Compose)

```bash
# Build and start everything
docker compose up --build -d

# View logs
docker compose logs -f api web
```

The app will be available at:
- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MinIO Console**: http://localhost:9001
- **Qdrant Dashboard**: http://localhost:6333/dashboard

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/health` | Health check |
| `GET` | `/api/v1/health/ready` | Readiness probe |
| `POST` | `/api/v1/auth/register` | Register new user |
| `POST` | `/api/v1/auth/login` | Login (JWT) |
| `POST` | `/api/v1/auth/refresh` | Refresh access token |
| `GET` | `/api/v1/auth/me` | Get current user |
| `GET` | `/api/v1/subjects` | List subjects |
| `POST` | `/api/v1/chapters` | Create chapter |
| `GET` | `/api/v1/chapters` | List user's chapters |
| `POST` | `/api/v1/sessions` | Create learning session |
| `GET` | `/api/v1/sessions` | List sessions |
| `POST` | `/api/v1/chat/{id}/messages` | Send message (SSE streaming) |
| `GET` | `/api/v1/chat/{id}/messages` | Get message history |
| `POST` | `/api/v1/documents/upload` | Upload document |
| `POST` | `/api/v1/documents/query` | RAG query |
| `POST` | `/api/v1/notes` | Create note |
| `GET` | `/api/v1/notes` | List notes |
| `POST` | `/api/v1/practice` | Generate practice set |
| `POST` | `/api/v1/practice/{id}/submit` | Submit answer |
| `GET` | `/api/v1/progress` | List progress |
| `GET` | `/api/v1/progress/summary` | Analytics summary |
| `GET` | `/api/v1/progress/due` | Due for review (SM-2) |

## Agent System

The platform uses a **Supervisor Agent** that routes student queries to specialized sub-agents:

| Agent | Purpose |
|-------|---------|
| **To-Do List Agent** | Generates hierarchical learning roadmaps |
| **Explanation Agent** | Multi-layered concept explanations |
| **Practice Mode Agent** | Bloom's taxonomy calibrated problems |
| **Revision Agent** | SM-2 spaced repetition reviews |
| **World Today Agent** | Current events connections (Indian context) |
| **Auto Note Builder** | Automatic Markdown note generation |
| **Socratic Agent** | Guided questioning methodology |
| **Code Helper Agent** | Programming assistance with examples |

## Key Features

- **Agentic RAG** — Dual-path retrieval: PageIndex (tree reasoning, 98.7% accuracy) + Qdrant vector search
- **SM-2 Spaced Repetition** — Scientifically-proven review scheduling
- **SSE Streaming** — Real-time token-by-token AI responses
- **Multi-LLM Routing** — Automatic model selection per task type
- **Living Notes** — Auto-generated notes that evolve with learning
- **CBSE Aligned** — Designed for Indian curriculum (Class 1-12)

## Development

```bash
# Run backend tests
cd apps/api && pytest

# Lint & format
ruff check . && ruff format .

# Type checking
pyright

# Frontend lint
cd apps/web && pnpm lint
```

## License

UNLICENSED — Private project by Suraj Kumar.

---

*"The best education isn't about answering questions — it's about creating a world where every answer leads to a better question."*
