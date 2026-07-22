"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { Plus, Search } from "lucide-react";
import Link from "next/link";
import { api, type MissionListResponse, type MissionStatus } from "@/lib/api";
import { MissionCard } from "@/components/missions/MissionCard";
import { cn } from "@/lib/utils";

const statuses: { label: string; value: MissionStatus | "" }[] = [
  { label: "All", value: "" },
  { label: "Running", value: "running" },
  { label: "Queued", value: "queued" },
  { label: "Completed", value: "completed" },
  { label: "Pending", value: "pending" },
  { label: "Failed", value: "failed" },
];

export default function MissionsPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState<MissionStatus | "">("");
  const [search, setSearch] = useState("");

  const { data, isLoading } = useQuery<MissionListResponse>({
    queryKey: ["missions", statusFilter],
    queryFn: () =>
      api.missions.list({ page_size: 100, status: statusFilter || undefined }),
    refetchInterval: 5000,
  });

  const missions = (data?.items ?? []).filter((m) =>
    search ? m.title.toLowerCase().includes(search.toLowerCase()) : true
  );

  return (
    <div className="h-full overflow-auto">
      <div className="max-w-5xl mx-auto px-6 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white">Missions</h1>
            <p className="text-slate-400 text-sm mt-1">
              {data?.total ?? 0} total missions
            </p>
          </div>
          <Link
            href="/missions/new"
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-medium transition-all shadow-lg shadow-indigo-500/25"
          >
            <Plus size={16} />
            New Mission
          </Link>
        </div>

        {/* Filters */}
        <div className="flex items-center gap-3 mb-6">
          {/* Search */}
          <div className="relative flex-1 max-w-sm">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search missions..."
              className="w-full pl-9 pr-3 py-2 text-sm rounded-lg bg-white/[0.04] border border-white/[0.08] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-indigo-500/50 focus:bg-white/[0.06] transition-all"
            />
          </div>

          {/* Status tabs */}
          <div className="flex items-center gap-1 p-1 rounded-lg bg-white/[0.04] border border-white/[0.06]">
            {statuses.map((s) => (
              <button
                key={s.value}
                onClick={() => setStatusFilter(s.value)}
                className={cn(
                  "px-3 py-1.5 rounded-md text-xs font-medium transition-all",
                  statusFilter === s.value
                    ? "bg-indigo-500 text-white shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-white/[0.04]"
                )}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        {/* Mission list */}
        <div className="space-y-2">
          {isLoading ? (
            Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="h-20 rounded-xl bg-white/[0.02] animate-pulse" />
            ))
          ) : missions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 rounded-xl border border-dashed border-white/10">
              <p className="text-slate-500 text-sm">No missions found</p>
              {!statusFilter && !search && (
                <Link
                  href="/missions/new"
                  className="mt-3 text-xs text-indigo-400 hover:text-indigo-300"
                >
                  Create your first mission →
                </Link>
              )}
            </div>
          ) : (
            missions.map((m) => (
              <MissionCard
                key={m.id}
                mission={m}
                onClick={() => router.push(`/missions/${m.id}`)}
              />
            ))
          )}
        </div>
      </div>
    </div>
  );
}
