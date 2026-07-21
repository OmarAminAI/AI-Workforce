
# AI Workforce OS Master Plan (Expanded)

## Vision
Build a production-grade AI Agent Runtime Platform that acts as an operating system for autonomous AI workers.

## Core Technology Decisions

### Backend
- FastAPI
- Python 3.12+
- uv + pyproject.toml
- SQLAlchemy 2.x
- Alembic
- Pydantic v2

### Frontend
- Next.js
- TypeScript
- TailwindCSS
- shadcn/ui
- React Flow
- Zustand
- TanStack Query
- Framer Motion

### Infrastructure
- Docker Compose
- PostgreSQL
- Redis
- Qdrant
- Ollama
- pgAdmin (optional)

### AI
- Runtime abstraction (NOT tightly coupled to LangGraph)
- LangGraph as orchestration backend
- MCP Tool Protocol
- Provider adapters:
  - OpenAI
  - Gemini
  - OpenRouter
  - Ollama

### Memory Architecture
- Working Memory
- Short-Term Memory
- Long-Term Semantic Memory (Qdrant)
- Persistent Memory (PostgreSQL)
- Cache (Redis)

### Quality
Backend:
- Ruff
- mypy
- pytest
- pytest-asyncio
- coverage
- pre-commit

Frontend:
- ESLint
- Prettier
- Vitest
- Playwright (later)

CI:
- GitHub Actions
- Lint
- Type Check
- Tests
- Build
- Docker Build

---

# Phase I (Days 1-3)

## Day 1
Objectives:
- Monorepo
- Docker Compose
- FastAPI
- Next.js
- PostgreSQL
- Redis
- Qdrant
- uv
- CI
- Health endpoint
- Base dashboard

Deliverable:
Complete local environment via docker compose up.

## Day 2
Build Runtime:
- Mission entity
- Task entity
- Runtime Engine
- Scheduler
- Event Bus
- Mission persistence
- Logging

Deliverable:
Dummy mission lifecycle.

## Day 3
Implement:
- BaseAgent
- Planner
- Supervisor
- Research
- Writer
- Critic

Deliverable:
Planner creates task graph and supervisor executes mock tasks.

---

# Phase II (Days 4-6)

## Day 4
Planning & Memory
- LLM Planner
- Task graph generation
- Working memory
- Semantic memory
- Episodic memory
- Memory viewer UI

## Day 5
Tool Layer
- MCP registry
- Browser
- Python sandbox
- Filesystem
- Terminal
- Search
- GitHub
- PDF Reader
- Permission system

## Day 6
Reflection
- Critic
- Retry policies
- Alternate model routing
- Confidence score
- Failure diagnosis
- Mission scoring

Deliverable:
Complete autonomous research mission.

---

# Phase III (Days 7-9)

## Day 7
Dashboard
- Mission timeline
- Execution graph
- Logs
- Agent states
- Token usage
- Cost
- Memory explorer

## Day 8
Observability
- OpenTelemetry
- Langfuse
- Metrics
- Latency
- Tool usage
- Model usage
- Cost analytics

## Day 9
Release
- Documentation
- Architecture diagrams
- README
- API Docs
- Screenshots
- Demo video
- Deployment

---

# Architecture

User
-> API Gateway
-> Runtime
-> Planner
-> TaskGraph
-> Scheduler
-> Agents
-> MCP Tool Layer
-> Reflection
-> Evaluation
-> Dashboard

LangGraph remains behind the Runtime abstraction so it can be replaced later without affecting the rest of the platform.

## Future Roadmap
v2:
- Human approval
- Neo4j
- Auth
- RBAC
- Multi-user
- Kubernetes

v3:
- Vision agents
- Distributed workers
- Plugin SDK
- Agent marketplace
- Multi-day execution
