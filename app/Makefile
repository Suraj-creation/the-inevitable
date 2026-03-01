# ══════════════════════════════════════════════════════════════
# The Inevitable — Makefile
# ══════════════════════════════════════════════════════════════
#
# Common development commands:
#   make dev          — Start dev stack (infra + backend + frontend)
#   make infra        — Start infrastructure only
#   make api          — Start FastAPI backend
#   make web          — Start Next.js frontend
#   make test         — Run backend tests
#   make migrate      — Run database migrations
#   make down         — Stop all docker services
# ══════════════════════════════════════════════════════════════

.PHONY: help dev infra api web test lint migrate down clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# ── Infrastructure ───────────────────────────────────────────

infra: ## Start infrastructure (PostgreSQL, Redis, Qdrant, Meilisearch, MinIO)
	docker compose up -d postgres redis qdrant meilisearch minio

down: ## Stop all Docker services
	docker compose down

logs: ## View API and web logs
	docker compose logs -f api web

# ── Backend ──────────────────────────────────────────────────

api: ## Start FastAPI dev server
	cd apps/api && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

api-prod: ## Start FastAPI with multiple workers
	cd apps/api && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4

celery: ## Start Celery worker
	cd apps/api && celery -A app.celery_app worker --loglevel=info --concurrency=2

# ── Frontend ─────────────────────────────────────────────────

web: ## Start Next.js dev server
	cd apps/web && pnpm dev

web-build: ## Build Next.js for production
	cd apps/web && pnpm build

# ── Database ─────────────────────────────────────────────────

migrate: ## Run Alembic migrations
	cd apps/api && alembic upgrade head

migrate-new: ## Create a new migration (usage: make migrate-new msg="add xyz table")
	cd apps/api && alembic revision --autogenerate -m "$(msg)"

migrate-down: ## Rollback last migration
	cd apps/api && alembic downgrade -1

migrate-history: ## Show migration history
	cd apps/api && alembic history

# ── Testing & Quality ────────────────────────────────────────

test: ## Run backend tests
	cd apps/api && pytest -v --tb=short

test-cov: ## Run tests with coverage report
	cd apps/api && pytest --cov=app --cov-report=html --cov-report=term-missing

lint: ## Lint backend code
	cd apps/api && ruff check . && ruff format --check .

format: ## Format backend code
	cd apps/api && ruff format .

typecheck: ## Run type checking
	cd apps/api && pyright

# ── Full Stack ───────────────────────────────────────────────

dev: infra ## Start full development stack
	@echo "Infrastructure started. Run 'make api' and 'make web' in separate terminals."

docker-build: ## Build all Docker images
	docker compose build

docker-up: ## Start everything with Docker Compose
	docker compose up -d

# ── Cleanup ──────────────────────────────────────────────────

clean: ## Clean generated files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf apps/api/htmlcov 2>/dev/null || true
	rm -rf apps/web/.next 2>/dev/null || true
