# Foundation architecture

The API persists mission intent in PostgreSQL before attempting queue delivery. Taskiq
publishes only the mission ID to a Redis Stream; PostgreSQL remains the sole source of
truth for status, task graphs, outputs, errors, confidence, and recovery.

```mermaid
flowchart LR
  Web[Next.js UI] --> API[FastAPI]
  API --> DB[(PostgreSQL)]
  API --> Stream[(Redis Stream)]
  Reconciler[API reconciler] --> Stream
  Stream --> Worker[Taskiq worker]
  Worker --> Lock[PostgreSQL advisory lock]
  Lock --> Runtime[Runtime engine]
  Runtime --> DB
  Worker --> Heartbeat[Redis heartbeat with TTL]
  Heartbeat --> Health[/api/v1/health]
```

Mission state follows `pending → queued → planning → running → completed|failed|cancelled`.
Terminal states are immutable. Each concurrently executed task opens its own
`AsyncSession`; ORM sessions and objects are never shared across asyncio tasks.

Delivery is at least once. The mission advisory lock prevents concurrent duplicate
execution, and the runtime reuses existing task graphs, retains completed outputs, resets
interrupted `running`/`retrying` tasks, and resumes incomplete work. Domain failures are
persisted in the mission result envelope. Queue retries are reserved for transient
infrastructure failures.
