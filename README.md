# AI Workforce OS

> **Production-grade AI Agent Runtime Platform** — an operating system for autonomous AI workers.

[![CI](https://github.com/your-org/ai-workforce/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/ai-workforce/actions)

---

## System Architecture

```mermaid
flowchart TB
      U[User] --> W[Next.js Dashboard]
      W --> A[FastAPI API Gateway]
      A --> R[RuntimeEngine]
      R --> P[PlannerAgent]
      P --> T[Task Graph]
      T --> S[TaskScheduler]
      S --> G[SupervisorAgent]
      G --> RA[ResearchAgent]
      G --> WA[WriterAgent]
      G --> CA[CriticAgent]
      G --> M[(PostgreSQL)]
      G --> E[(Redis EventBus)]
      G --> Q[(Qdrant)]
```

```mermaid
flowchart LR
      subgraph Frontend
            D[Dashboard]
            M1[Missions Pages]
            H[HTTP API Client]
      end

      subgraph Backend
            API[FastAPI v1 Router]
            RT[Runtime Engine]
            AG[Agent Layer]
            DB[(PostgreSQL)]
            EB[(Redis Event Bus)]
      end

      D --> H
      M1 --> H
      H --> API
      API --> RT
      RT --> AG
      RT --> DB
      RT --> EB
      AG --> DB
```

```mermaid
sequenceDiagram
      participant User
      participant Web as Next.js UI
      participant API as FastAPI
      participant RT as RuntimeEngine
      participant P as PlannerAgent
      participant S as SupervisorAgent
      participant DB as PostgreSQL

      User->>Web: Create mission
      Web->>API: POST /api/v1/missions
      API->>DB: Persist mission
      API->>RT: submit_mission(mission_id)
      RT->>P: plan(mission)
      P->>DB: Persist tasks
      RT->>S: execute(mission, tasks)
      S->>DB: Update task status/output
      S-->>RT: Aggregated task outputs
      RT->>DB: Save mission.result and final status
      RT-->>API: Mission completed
      API-->>Web: Mission response
```

### Runtime Topology

```mermaid
flowchart TB
      subgraph Local Development
            Compose[docker compose]
            Postgres[(PostgreSQL 16)]
            Redis[(Redis 7)]
            Qdrant[(Qdrant)]
            Ollama[(Ollama)]
            API[FastAPI :8000]
            Web[Next.js :3000]
      end

      Compose --> API
      Compose --> Web
      API --> Postgres
      API --> Redis
      API --> Qdrant
      API --> Ollama
      Web --> API
```

## Data Flow

```mermaid
flowchart TB
      C[Mission Create Request] --> M[(Mission Record)]
      M --> P[Planner creates tasks]
      P --> T[(Task Records)]
      T --> S[Supervisor schedules waves]
      S --> A[Agent execution]
      A --> O[(Task output_data)]
      O --> R[(Mission result)]
      O --> C2[(Mission confidence_score)]
```

## Repository Layout

```mermaid
flowchart TB
      Root[AI Workforce OS]
      Root --> API[apps/api]
      Root --> WEB[apps/web]
      Root --> DOCS[AI_Workforce_OS_Master_Plan.md]
      Root --> TODO[AI_Workforce_TODO.md]
      Root --> REPORT[AI_Workforce_SWE_REPORT.md]

      API --> Agents[src/agents]
      API --> Routes[src/api/v1]
      API --> Core[src/core]
      API --> Models[src/models]
      API --> Runtime[src/runtime]
      API --> Schemas[src/schemas]
      WEB --> App[app/]
      WEB --> Components[components/]
      WEB --> Lib[lib/]
```

## Architecture Summary

The platform is organized around a clear separation between the user-facing dashboard, the API layer, and the runtime engine. The Next.js frontend handles mission creation, status visibility, and dashboard navigation. FastAPI exposes mission and task endpoints, persists data in PostgreSQL, and triggers background execution. The runtime layer plans tasks, schedules them, routes them to specialized agents, and records mission output. Redis carries event notifications, while Qdrant and Ollama are reserved for the next memory and model stages.

LangGraph is intentionally kept behind the runtime abstraction so the orchestration layer can change without rewriting the API, model, or UI surfaces.

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | FastAPI · Python 3.12 · uv · SQLAlchemy 2.x · Alembic · Pydantic v2 |
| **Frontend** | Next.js 16 · TypeScript · TailwindCSS · React Flow · TanStack Query |
| **Infrastructure** | Docker Compose · PostgreSQL 16 · Taskiq Redis Streams · Qdrant · Ollama |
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
uv run alembic upgrade head
uv run uvicorn src.main:app --reload
# In a second terminal:
uv run taskiq worker src.runtime.queue:broker --ack-type when_executed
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

Foundation operations documentation:

- [Architecture](docs/ARCHITECTURE.md)
- [Operations](docs/OPERATIONS.md)
- [Legacy database adoption](docs/MIGRATION_ADOPTION.md)
- [Recovery](docs/RECOVERY.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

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
