# AI Workforce OS

> **Production-grade AI Agent Runtime Platform** — an operating system for autonomous AI workers.

[![CI](https://github.com/your-org/ai-workforce/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/ai-workforce/actions)

---

## Architecture

```
User → Next.js Dashboard (Port 3000)
         ↓
     FastAPI Runtime (Port 8000)
         ↓
   RuntimeEngine → EventBus (Redis)
         ↓
   PlannerAgent → TaskGraph
         ↓
   Scheduler → Agents [Research · Writer · Critic]
         ↓
   PostgreSQL · Qdrant · Redis
```

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | FastAPI · Python 3.12 · uv · SQLAlchemy 2.x · Alembic · Pydantic v2 |
| **Frontend** | Next.js 15 · TypeScript · TailwindCSS · shadcn/ui · React Flow · Zustand |
| **Infrastructure** | Docker Compose · PostgreSQL 16 · Redis 7 · Qdrant · Ollama |
| **AI** | LangGraph (behind Runtime abstraction) · MCP Tool Protocol |
| **Quality** | Ruff · mypy · pytest · ESLint · Playwright |

---

## Quick Start

### Prerequisites
- Docker Desktop (running)
- Node.js 20+
- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (`pip install uv`)

### 1. Clone & Configure

```bash
git clone https://github.com/your-org/ai-workforce.git
cd ai-workforce
cp .env.example .env
# Edit .env — set your LLM provider API keys
```

### 2. Start Everything

```bash
docker compose up
```

Services:
- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/api/docs
- **pgAdmin** (optional): `docker compose --profile tools up`  → http://localhost:5050

### 3. Run Locally (Dev Mode)

**Backend:**
```bash
cd apps/api
uv sync --dev
cp ../../.env.example .env  # Edit with local DB/Redis URLs
uv run uvicorn src.main:app --reload
```

**Frontend:**
```bash
cd apps/web
npm install
npm run dev
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Full health check |
| `GET` | `/api/v1/missions` | List missions (paginated) |
| `POST` | `/api/v1/missions` | Create & trigger a mission |
| `GET` | `/api/v1/missions/{id}` | Get mission with tasks |
| `PATCH` | `/api/v1/missions/{id}` | Update mission |
| `DELETE` | `/api/v1/missions/{id}` | Delete mission |
| `POST` | `/api/v1/missions/{id}/cancel` | Cancel running mission |
| `GET` | `/api/v1/missions/{id}/tasks` | List mission tasks |

---

## Development

### Run Tests (Backend)
```bash
cd apps/api
uv run pytest tests/ -v
```

### Run Migrations
```bash
cd apps/api
uv run alembic revision --autogenerate -m "initial"
uv run alembic upgrade head
```

### Lint & Format
```bash
uv run ruff check src/ --fix
uv run ruff format src/
uv run mypy src/
```

---

## Project Structure

```
ai-workforce/
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── src/
│   │   │   ├── agents/         # AI agents (Planner, Supervisor, Research, Writer, Critic)
│   │   │   ├── api/v1/         # REST endpoints
│   │   │   ├── core/           # Config, DB, Redis, EventBus
│   │   │   ├── models/         # SQLAlchemy models
│   │   │   ├── runtime/        # RuntimeEngine, Scheduler
│   │   │   └── schemas/        # Pydantic schemas
│   │   └── tests/
│   └── web/                    # Next.js frontend
│       └── app/
│           ├── page.tsx        # Dashboard
│           └── missions/       # Mission pages
├── docker-compose.yml
└── .github/workflows/ci.yml
```

---

## Roadmap

- **Phase I** ✅ — Monorepo, infrastructure, API, runtime engine, agents, dashboard
- **Phase II** — LLM planner, memory (working/semantic/episodic), MCP tools, reflection
- **Phase III** — Observability (OpenTelemetry/Langfuse), full dashboard, documentation

**v2**: Human approval, Neo4j, Auth, RBAC, multi-user, Kubernetes  
**v3**: Vision agents, distributed workers, Plugin SDK, Agent Marketplace
