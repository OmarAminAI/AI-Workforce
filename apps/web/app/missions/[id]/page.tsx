"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  StopCircle,
  Trash2,
  Clock,
  Zap,
  CheckCircle2,
  AlertTriangle,
  Brain,
} from "lucide-react";
import { api, type Mission } from "@/lib/api";
import { cn, formatDuration, scoreToLabel } from "@/lib/utils";
import { TaskGraph } from "@/components/graph/TaskGraph";
import { MissionResultPanel } from "@/components/missions/MissionResultPanel";

const statusBadge: Record<string, string> = {
  pending:   "text-slate-400 bg-slate-400/10 border-slate-400/20",
  queued:    "text-cyan-400 bg-cyan-400/10 border-cyan-400/20",
  planning:  "text-blue-400 bg-blue-400/10 border-blue-400/20",
  running:   "text-amber-400 bg-amber-400/10 border-amber-400/20",
  completed: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  failed:    "text-rose-400 bg-rose-400/10 border-rose-400/20",
  cancelled: "text-slate-500 bg-slate-500/10 border-slate-500/20",
};

export default function MissionDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const id = params.id;

  const { data: mission, isLoading, error } = useQuery<Mission>({
    queryKey: ["mission", id],
    queryFn: () => api.missions.get(id),
    refetchInterval: (q) =>
      ["pending", "queued", "planning", "running"].includes(q.state.data?.status ?? "")
        ? 2000
        : 10000,
  });

  const cancelMutation = useMutation({
    mutationFn: () => api.missions.cancel(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["mission", id] }),
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.missions.delete(id),
    onSuccess: () => router.push("/missions"),
  });

  if (isLoading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-slate-400 text-sm">Loading mission...</p>
        </div>
      </div>
    );
  }

  if (error || !mission) {
    return (
      <div className="h-full flex items-center justify-center">
        <p className="text-rose-400">Mission not found</p>
      </div>
    );
  }

  const isActive = ["pending", "queued", "planning", "running"].includes(mission.status);
  const canDelete = !isActive;

  return (
    <div className="h-full overflow-auto">
      <div className="max-w-5xl mx-auto px-6 py-8">
        {/* Back */}
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-slate-400 hover:text-slate-200 text-sm mb-6 transition-colors"
        >
          <ArrowLeft size={16} />
          Back to Missions
        </button>

        {/* Mission Header */}
        <div className="flex items-start justify-between gap-4 mb-6">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-2xl font-bold text-white">{mission.title}</h1>
              <span
                className={cn(
                  "inline-flex items-center text-xs font-medium px-2.5 py-1 rounded-full border capitalize",
                  statusBadge[mission.status] ?? statusBadge.pending
                )}
              >
                {isActive && (
                  <span className="w-1.5 h-1.5 rounded-full bg-current mr-1.5 animate-pulse" />
                )}
                {mission.status}
              </span>
            </div>
            <p className="mt-2 text-slate-400 text-sm">{mission.objective}</p>
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2 shrink-0">
            {isActive && (
              <button
                onClick={() => cancelMutation.mutate()}
                disabled={cancelMutation.isPending}
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 hover:bg-amber-500/20 text-xs font-medium transition-all disabled:opacity-50"
              >
                <StopCircle size={14} />
                Cancel
              </button>
            )}
            {canDelete && (
              <button
                onClick={() => {
                  if (confirm("Delete this mission?")) deleteMutation.mutate();
                }}
                disabled={deleteMutation.isPending}
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-400 hover:bg-rose-500/20 text-xs font-medium transition-all disabled:opacity-50"
              >
                <Trash2 size={14} />
                Delete
              </button>
            )}
          </div>
        </div>

        {/* Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          {[
            {
              label: "Duration",
              value: formatDuration(mission.started_at, mission.completed_at),
              icon: <Clock size={14} />,
            },
            {
              label: "Tasks",
              value: `${mission.tasks.filter((t) => t.status === "completed").length} / ${mission.tasks.length}`,
              icon: <Zap size={14} />,
            },
            {
              label: "Confidence",
              value: mission.confidence_score != null
                ? `${Math.round(mission.confidence_score * 100)}% — ${scoreToLabel(mission.confidence_score)}`
                : "—",
              icon: <Brain size={14} />,
            },
            {
              label: "Cost",
              value: mission.cost_usd != null ? `$${mission.cost_usd.toFixed(4)}` : "—",
              icon: <CheckCircle2 size={14} />,
            },
          ].map((m) => (
            <div key={m.label} className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-4">
              <div className="flex items-center gap-1.5 text-slate-500 text-xs mb-1">
                {m.icon}
                {m.label}
              </div>
              <p className="text-sm font-semibold text-white">{m.value}</p>
            </div>
          ))}
        </div>

        {mission.result && <MissionResultPanel result={mission.result} />}

        {/* Task Graph */}
        {mission.tasks.length > 0 && (
          <div className="mb-6">
            <h2 className="text-sm font-semibold text-slate-200 mb-3">Task Graph</h2>
            <TaskGraph tasks={mission.tasks} />
          </div>
        )}

        {/* Task Table */}
        {mission.tasks.length > 0 && (
          <div>
            <h2 className="text-sm font-semibold text-slate-200 mb-3">Tasks</h2>
            <div className="rounded-xl border border-white/[0.06] overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/[0.06] bg-white/[0.02]">
                    {["Task", "Agent", "Status", "Retries", "Duration"].map((h) => (
                      <th
                        key={h}
                        className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider"
                      >
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/[0.04]">
                  {[...mission.tasks]
                    .sort((a, b) => a.order - b.order)
                    .map((task) => (
                      <tr key={task.id} className="hover:bg-white/[0.02] transition-colors">
                        <td className="px-4 py-3 font-medium text-white">
                          {task.name}
                          {task.error && (
                            <p className="mt-1 max-w-xs text-xs font-normal text-rose-400">
                              {task.error}
                            </p>
                          )}
                        </td>
                        <td className="px-4 py-3 text-slate-400 capitalize">
                          {task.agent_type ?? "—"}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={cn(
                              "inline-flex items-center text-xs font-medium px-2 py-0.5 rounded-full border capitalize",
                              statusBadge[task.status] ?? statusBadge.pending
                            )}
                          >
                            {task.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-400">{task.retry_count}</td>
                        <td className="px-4 py-3 text-slate-400">
                          {formatDuration(task.started_at, task.completed_at)}
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Error */}
        {mission.error && (
          <div className="mt-6 p-4 rounded-xl border border-rose-500/20 bg-rose-500/5">
            <div className="flex items-center gap-2 mb-2">
              <AlertTriangle size={14} className="text-rose-400" />
              <p className="text-xs font-medium text-rose-400">Mission Error</p>
            </div>
            <p className="text-xs text-slate-400 font-mono">{mission.error}</p>
          </div>
        )}
      </div>
    </div>
  );
}
