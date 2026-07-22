const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body?.detail ?? res.statusText);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Types ────────────────────────────────────────────────────────────────────

export type MissionStatus =
  | "pending"
  | "queued"
  | "planning"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export type MissionPriority = "low" | "medium" | "high" | "critical";

export interface MissionSummary {
  id: string;
  title: string;
  status: MissionStatus;
  priority: MissionPriority;
  confidence_score: number | null;
  cost_usd: number | null;
  created_at: string;
  completed_at: string | null;
}

export interface TaskSummary {
  id: string;
  name: string;
  task_type: string;
  status: string;
  agent_type: string | null;
  depends_on: string[];
  order: number;
  retry_count: number;
  error: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface Task extends TaskSummary {
  mission_id: string;
  description: string | null;
  max_retries: number;
  input_data: Record<string, unknown>;
  output_data: Record<string, unknown> | null;
  token_usage: Record<string, unknown>;
  logs: unknown[];
  updated_at: string;
}

export interface TaskFailure {
  task_id: string;
  name: string;
  error: string;
}

export interface MissionResult {
  task_outputs: Record<string, Record<string, unknown>>;
  completed_task_ids: string[];
  failed_tasks: TaskFailure[];
  skipped_task_ids: string[];
}

export interface Mission extends MissionSummary {
  description: string | null;
  objective: string;
  llm_provider: string | null;
  llm_model: string | null;
  config: Record<string, unknown>;
  result: MissionResult | null;
  error: string | null;
  token_usage: Record<string, unknown>;
  updated_at: string;
  started_at: string | null;
  tasks: TaskSummary[];
}

export interface MissionListResponse {
  items: MissionSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface MissionCreate {
  title: string;
  objective: string;
  description?: string;
  priority?: MissionPriority;
  llm_provider?: string;
  llm_model?: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  env: string;
  uptime_seconds: number;
  checks: Record<string, string>;
}

// ─── API Functions ─────────────────────────────────────────────────────────────

export const api = {
  health: {
    get: () => request<HealthResponse>("/api/v1/health"),
  },
  missions: {
    list: (params?: { page?: number; page_size?: number; status?: string }) => {
      const qs = new URLSearchParams();
      if (params?.page) qs.set("page", String(params.page));
      if (params?.page_size) qs.set("page_size", String(params.page_size));
      if (params?.status) qs.set("status", params.status);
      return request<MissionListResponse>(`/api/v1/missions?${qs}`);
    },
    get: (id: string) => request<Mission>(`/api/v1/missions/${id}`),
    create: (payload: MissionCreate) =>
      request<Mission>("/api/v1/missions", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    cancel: (id: string) =>
      request<Mission>(`/api/v1/missions/${id}/cancel`, { method: "POST" }),
    delete: (id: string) =>
      request<void>(`/api/v1/missions/${id}`, { method: "DELETE" }),
    tasks: (missionId: string) =>
      request<Task[]>(`/api/v1/missions/${missionId}/tasks`),
  },
};
