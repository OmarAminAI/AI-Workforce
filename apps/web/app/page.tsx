"use client";

import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { Zap, CheckCircle2, AlertTriangle, TrendingUp, Plus } from "lucide-react";
import Link from "next/link";
import { api, type MissionListResponse } from "@/lib/api";
import { StatsCard } from "@/components/dashboard/StatsCard";
import { MissionCard } from "@/components/missions/MissionCard";
import { ActivityFeed } from "@/components/dashboard/ActivityFeed";

export default function DashboardPage() {
  const router = useRouter();

  const { data: missionsData, isLoading } = useQuery<MissionListResponse>({
    queryKey: ["missions"],
    queryFn: () => api.missions.list({ page_size: 50 }),
    refetchInterval: 5000,
  });

  const missions = missionsData?.items ?? [];
  const running   = missions.filter((m) => m.status === "running").length;
  const completed = missions.filter((m) => m.status === "completed").length;
  const failed    = missions.filter((m) => m.status === "failed").length;
  const scoredMissions = missions.filter((m) => m.confidence_score != null);
  const avgScore = scoredMissions.length
    ? scoredMissions.reduce((sum, mission) => sum + (mission.confidence_score ?? 0), 0) /
      scoredMissions.length
    : null;

  return (
    <div className="h-full overflow-auto">
      <div className="max-w-7xl mx-auto px-6 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-white">Dashboard</h1>
            <p className="text-slate-400 text-sm mt-1">
              AI Agent Runtime — {missions.length} missions total
            </p>
          </div>
          <Link
            href="/missions/new"
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-medium transition-all duration-150 shadow-lg shadow-indigo-500/25 hover:shadow-indigo-500/40"
          >
            <Plus size={16} />
            New Mission
          </Link>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatsCard
            label="Running"
            value={running}
            sub="active agents"
            icon={<Zap size={18} />}
            accent="amber"
          />
          <StatsCard
            label="Completed"
            value={completed}
            sub="all time"
            icon={<CheckCircle2 size={18} />}
            accent="emerald"
          />
          <StatsCard
            label="Failed"
            value={failed}
            sub="need review"
            icon={<AlertTriangle size={18} />}
            accent="rose"
          />
          <StatsCard
            label="Avg Score"
            value={avgScore == null ? "—" : `${Math.round(avgScore * 100)}%`}
            sub="confidence"
            icon={<TrendingUp size={18} />}
            accent="indigo"
          />
        </div>

        {/* Missions Feed */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Missions */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-sm font-semibold text-slate-200">Recent Missions</h2>
              <Link href="/missions" className="text-xs text-indigo-400 hover:text-indigo-300 transition-colors">
                View all →
              </Link>
            </div>
            <div className="space-y-2">
              {isLoading ? (
                Array.from({ length: 4 }).map((_, i) => (
                  <div key={i} className="h-20 rounded-xl bg-white/[0.02] animate-pulse" />
                ))
              ) : missions.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 rounded-xl border border-dashed border-white/10 text-center">
                  <Zap size={32} className="text-slate-600 mb-3" />
                  <p className="text-slate-500 text-sm">No missions yet</p>
                  <Link href="/missions/new" className="mt-3 text-xs text-indigo-400 hover:text-indigo-300">
                    Create your first mission →
                  </Link>
                </div>
              ) : (
                missions
                  .slice(0, 6)
                  .map((m) => (
                    <MissionCard
                      key={m.id}
                      mission={m}
                      onClick={() => router.push(`/missions/${m.id}`)}
                    />
                  ))
              )}
            </div>
          </div>

          {/* Activity / Running Missions */}
          <ActivityFeed />
        </div>
      </div>
    </div>
  );
}
