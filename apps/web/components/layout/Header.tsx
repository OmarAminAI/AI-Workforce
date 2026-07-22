"use client";

import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { api, type HealthResponse } from "@/lib/api";
import { cn } from "@/lib/utils";

export function Header() {
  const { data: health, isLoading, refetch, isRefetching } = useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: api.health.get,
    refetchInterval: 15000,
  });

  const dbOk = health?.checks?.database === "ok";
  const redisOk = health?.checks?.redis === "ok";
  return (
    <header className="h-16 shrink-0 border-b border-white/[0.06] bg-[#0A0D18]/80 backdrop-blur-md px-6 flex items-center justify-between">
      {/* Search or title placeholder */}
      <div className="flex items-center gap-3">
        <span className="text-xs font-semibold text-slate-400 uppercase tracking-widest">
          AI Agent Platform
        </span>
      </div>

      {/* Infrastructure Status */}
      <div className="flex items-center gap-4">
        {/* DB Status */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-white/[0.02] border border-white/[0.04]">
          <span className="text-[10px] text-slate-500 font-medium">DB:</span>
          <span
            className={cn(
              "w-1.5 h-1.5 rounded-full",
              isLoading ? "bg-slate-500" : dbOk ? "bg-emerald-400" : "bg-rose-400"
            )}
          />
          <span className="text-[10px] text-slate-300 font-mono">
            {isLoading ? "..." : dbOk ? "Connected" : "Offline"}
          </span>
        </div>

        {/* Redis Status */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-white/[0.02] border border-white/[0.04]">
          <span className="text-[10px] text-slate-500 font-medium">Redis:</span>
          <span
            className={cn(
              "w-1.5 h-1.5 rounded-full",
              isLoading ? "bg-slate-500" : redisOk ? "bg-emerald-400" : "bg-rose-400"
            )}
          />
          <span className="text-[10px] text-slate-300 font-mono">
            {isLoading ? "..." : redisOk ? "Connected" : "Offline"}
          </span>
        </div>

        {/* Refetch Trigger */}
        <button
          onClick={() => refetch()}
          className="p-1.5 rounded-lg text-slate-500 hover:text-slate-200 hover:bg-white/[0.04] transition-all"
          title="Refresh Status"
        >
          <RefreshCw size={14} className={cn(isRefetching && "animate-spin")} />
        </button>
      </div>
    </header>
  );
}
