# AI Workforce OS Todo

Last updated: 2026-07-21

## Status Legend
- [ ] not started
- [~] in progress
- [x] done

## Current Focus
- [~] Backend mission runtime is partially implemented and under validation.
- [~] Keep this list updated as implementation work moves forward.

## Phase I - Day 1
- [x] Monorepo structure in place
- [x] Docker Compose scaffolding present
- [x] FastAPI backend scaffold present
- [x] Next.js frontend scaffold present
- [x] PostgreSQL, Redis, and Qdrant services defined in compose
- [x] uv-based Python project setup present
- [x] CI baseline planned in the master plan
- [x] Health endpoint implemented
- [x] Base dashboard page exists

## Phase I - Day 2
- [x] Mission entity implemented
- [x] Task entity implemented
- [x] Runtime engine implemented
- [x] Task scheduler implemented
- [x] Event bus implemented
- [x] Mission persistence path implemented
- [x] Logging hooks present
- [x] Mission lifecycle smoke-tested through API tests

## Phase I - Day 3
- [x] BaseAgent contract implemented
- [x] PlannerAgent implemented
- [x] SupervisorAgent implemented
- [x] ResearchAgent implemented
- [x] WriterAgent implemented
- [x] CriticAgent implemented
- [x] Planner creates a task graph
- [x] Supervisor executes mock tasks

## Phase II - Day 4
- [ ] LLM planner
- [ ] Task graph generation from model output
- [ ] Working memory
- [ ] Semantic memory
- [ ] Episodic memory
- [ ] Memory viewer UI

## Phase II - Day 5
- [ ] MCP registry
- [ ] Browser tool
- [ ] Python sandbox
- [ ] Filesystem tool
- [ ] Terminal tool
- [ ] Search tool
- [ ] GitHub tool
- [ ] PDF reader
- [ ] Permission system

## Phase II - Day 6
- [ ] Critic-driven reflection loop
- [ ] Retry policies
- [ ] Alternate model routing
- [ ] Confidence scoring refinements
- [ ] Failure diagnosis
- [ ] Mission scoring

## Phase III - Day 7
- [ ] Mission timeline UI
- [ ] Execution graph UI
- [ ] Logs viewer
- [ ] Agent state views
- [ ] Token usage display
- [ ] Cost display
- [ ] Memory explorer UI

## Phase III - Day 8
- [ ] OpenTelemetry
- [ ] Langfuse
- [ ] Metrics pipeline
- [ ] Latency tracking
- [ ] Tool usage tracking
- [ ] Model usage tracking
- [ ] Cost analytics

## Phase III - Day 9
- [ ] Documentation refresh
- [ ] Architecture diagrams
- [ ] README polish
- [ ] API docs
- [ ] Screenshots
- [ ] Demo video
- [ ] Deployment packaging

## Follow-up Work
- [~] Persist mission-level result output after runtime execution
- [~] Normalize task routing for persisted task types
- [ ] Surface mission result in the frontend mission detail view
- [ ] Add a mission execution test that asserts mission.result is populated
