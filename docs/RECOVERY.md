# Mission recovery

The API reconciler periodically selects all `pending` missions and `queued` missions older
than `QUEUE_STALE_AFTER`, republishes their IDs, and refreshes their queue age. If Redis is
down, mission creation still returns HTTP 201 with status `pending`; reconciliation restores
delivery after Redis returns.

On worker startup a no-op recovery probe wakes Redis Stream consumption. This is required
because the broker performs stale-entry auto-claim after a new read; the probe contains no
mission data and stores no result.

On redelivery the worker:

1. exits immediately for terminal or cancelled missions;
2. obtains a PostgreSQL advisory lock for the mission UUID;
3. reuses an existing task graph;
4. retains completed tasks and outputs;
5. resets interrupted `running` and `retrying` tasks to `pending`;
6. continues valid branches and marks descendants of failed tasks `skipped`;
7. persists partial outputs and structured failures before acknowledgement.

User cancellation writes terminal `cancelled` state. Worker shutdown is different: it
leaves execution resumable and relies on unacknowledged Redis Stream redelivery.

Future agents that invoke externally side-effecting tools must send mission/task IDs as
idempotency keys; database idempotency cannot deduplicate an external service by itself.
