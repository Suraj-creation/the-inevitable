#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════
# The Inevitable — Development Setup Script
# ═══════════════════════════════════════════════════════════════
# Initializes the complete dev environment in one command.
#
# Usage:
#   chmod +x infrastructure/scripts/setup-dev.sh
#   ./infrastructure/scripts/setup-dev.sh
# ═══════════════════════════════════════════════════════════════

set -euo pipefail

echo "══════════════════════════════════════════════════════"
echo "  The Inevitable — Development Setup"
echo "══════════════════════════════════════════════════════"

# ── 1. Check prerequisites ──────────────────────────────────

command -v docker >/dev/null 2>&1 || { echo "❌ Docker required. Install: https://docs.docker.com/install"; exit 1; }
command -v docker compose >/dev/null 2>&1 || command -v docker-compose >/dev/null 2>&1 || { echo "❌ Docker Compose required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js required. Install: https://nodejs.org"; exit 1; }
command -v pnpm >/dev/null 2>&1 || { echo "❌ pnpm required. Install: npm i -g pnpm"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3.12+ required"; exit 1; }

echo "✅ All prerequisites found"

# ── 2. Environment setup ────────────────────────────────────

if [ ! -f .env ]; then
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo "⚠️  Edit .env with your API keys before running the app."
else
    echo "✅ .env already exists"
fi

# ── 3. Docker services ──────────────────────────────────────

echo "🐳 Starting Docker services (PostgreSQL, Redis, Qdrant, MinIO, Meilisearch)..."
docker compose up -d postgres redis qdrant minio meilisearch

echo "⏳ Waiting for PostgreSQL to be ready..."
for i in $(seq 1 30); do
    if docker compose exec -T postgres pg_isready -U postgres >/dev/null 2>&1; then
        echo "✅ PostgreSQL ready"
        break
    fi
    sleep 1
done

# Create dev and test databases
echo "📦 Creating databases..."
docker compose exec -T postgres psql -U postgres -c "CREATE DATABASE inevitable;" 2>/dev/null || true
docker compose exec -T postgres psql -U postgres -c "CREATE DATABASE inevitable_test;" 2>/dev/null || true
docker compose exec -T postgres psql -U postgres -d inevitable -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || true
docker compose exec -T postgres psql -U postgres -d inevitable_test -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || true

# ── 4. Python backend setup ─────────────────────────────────

echo "🐍 Setting up Python backend..."
cd apps/api

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate

pip install -e ".[dev]" --quiet 2>/dev/null || pip install -e . --quiet

echo "🗄️  Running database migrations..."
alembic upgrade head || echo "⚠️  Migration failed (may need manual fix)"

cd ../..

# ── 5. Frontend setup ───────────────────────────────────────

echo "📦 Installing frontend dependencies..."
pnpm install

# ── 6. Summary ──────────────────────────────────────────────

echo ""
echo "══════════════════════════════════════════════════════"
echo "  ✅ Setup Complete!"
echo "══════════════════════════════════════════════════════"
echo ""
echo "  Start development:"
echo "    API:      cd apps/api && source .venv/bin/activate && uvicorn app.main:app --reload"
echo "    Frontend: pnpm --filter web dev"
echo "    Worker:   cd apps/api && celery -A app.core.celery_app worker -l info"
echo "    All:      make dev  (or use turbo: pnpm dev)"
echo ""
echo "  Services:"
echo "    PostgreSQL:  localhost:5432"
echo "    Redis:       localhost:6379"
echo "    Qdrant:      localhost:6333"
echo "    MinIO:       localhost:9000  (console: 9001)"
echo "    Meilisearch: localhost:7700"
echo ""
echo "  ⚠️  Don't forget to set your GEMINI_API_KEY in .env!"
echo ""
