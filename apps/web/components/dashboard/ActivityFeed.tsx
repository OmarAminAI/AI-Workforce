"use client";

import { useQuery } from "@tanstack/react-query";
import { ListTodo, Play, CheckCircle2, AlertCircle } from "lucide-react";
import { api, type MissionListResponse } from "@/lib/api";
import { formatRelative } from "@/lib/utils";

interface ActivityItem {
  id: string;
  title: string;
  type: "created" | "completed" | "failed";
  timestamp: string;
  detail: string;
}

export function ActivityFeed() {
  const { data: missionsData } = useQuery<MissionListResponse>({
    queryKey: ["missions"],
    queryFn: () => api.missions.list({ page_size: 10 }),
    refetchInterval: 5000,
  });

  const missions = missionsData?.items ?? [];

  // Generate activities based on mission list
  const activities: ActivityItem[] = missions.flatMap((m) => {
    const list: ActivityItem[] = [];

    // Created / Started activity
    list.push({
      id: `${m.id}-start`,
      title: m.title,
      type: "created",
      timestamp: m.created_at,
      detail: `Mission created with status ${m.status}.`,
    });

    // Completed activity
    if (m.status === "completed" && m.completed_at) {
      list.push({
        id: `${m.id}-complete`,
        title: m.title,
        type: "completed",
        timestamp: m.completed_at,
        detail:
          m.confidence_score == null
            ? "Mission completed."
            : `Mission completed with ${Math.round(m.confidence_score * 100)}% confidence.`,
      });
    }

    // Failed activity
    if (m.status === "failed") {
      list.push({
        id: `${m.id}-fail`,
        title: m.title,
        type: "failed",
        timestamp: m.completed_at || m.created_at,
        detail: "Mission failed.",
      });
    }

    return list;
  });

  // Sort by latest
  const sortedActivities = activities
    .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
    .slice(0, 10);

  return (
    <div className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-5">
      <div className="flex items-center gap-2 mb-4">
        <ListTodo size={16} className="text-indigo-400" />
        <h3 className="text-sm font-semibold text-slate-200">Execution Log</h3>
      </div>

      <div className="space-y-4">
        {sortedActivities.length === 0 ? (
          <p className="text-xs text-slate-500 py-4 text-center">No recent activities</p>
        ) : (
          sortedActivities.map((act) => (
            <div key={act.id} className="flex gap-3 text-xs leading-relaxed">
              <div className="mt-0.5 shrink-0">
                {act.type === "created" && (
                  <div className="w-5 h-5 rounded-full bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
                    <Play size={10} className="fill-current" />
                  </div>
                )}
                {act.type === "completed" && (
                  <div className="w-5 h-5 rounded-full bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                    <CheckCircle2 size={10} />
                  </div>
                )}
                {act.type === "failed" && (
                  <div className="w-5 h-5 rounded-full bg-rose-500/10 border border-rose-500/20 flex items-center justify-center text-rose-400">
                    <AlertCircle size={10} />
                  </div>
                )}
              </div>

              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-semibold text-slate-300 truncate">{act.title}</p>
                  <span className="text-[10px] text-slate-500 shrink-0">
                    {formatRelative(act.timestamp)}
                  </span>
                </div>
                <p className="text-slate-500 mt-0.5">{act.detail}</p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
