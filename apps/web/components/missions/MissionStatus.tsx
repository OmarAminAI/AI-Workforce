"use client";

import { cn } from "@/lib/utils";
import { type MissionStatus as StatusType } from "@/lib/api";

const statusConfig: Record<
  StatusType,
  { label: string; bg: string; text: string; border: string; dot: string }
> = {
  pending: {
    label: "Pending",
    bg: "bg-slate-500/10",
    text: "text-slate-400",
    border: "border-slate-500/20",
    dot: "bg-slate-500",
  },
  queued: {
    label: "Queued",
    bg: "bg-cyan-500/10",
    text: "text-cyan-400",
    border: "border-cyan-500/20",
    dot: "bg-cyan-400",
  },
  planning: {
    label: "Planning",
    bg: "bg-blue-500/10",
    text: "text-blue-400",
    border: "border-blue-500/20",
    dot: "bg-blue-400",
  },
  running: {
    label: "Running",
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    border: "border-amber-500/20",
    dot: "bg-amber-400",
  },
  completed: {
    label: "Completed",
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    border: "border-emerald-500/20",
    dot: "bg-emerald-400",
  },
  failed: {
    label: "Failed",
    bg: "bg-rose-500/10",
    text: "text-rose-400",
    border: "border-rose-500/20",
    dot: "bg-rose-400",
  },
  cancelled: {
    label: "Cancelled",
    bg: "bg-slate-500/15",
    text: "text-slate-500",
    border: "border-slate-500/10",
    dot: "bg-slate-500",
  },
};

interface MissionStatusProps {
  status: StatusType;
  className?: string;
}

export function MissionStatus({ status, className }: MissionStatusProps) {
  const config = statusConfig[status] ?? statusConfig.pending;
  const isExecuting = status === "queued" || status === "running" || status === "planning";

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border capitalize transition-all select-none",
        config.bg,
        config.text,
        config.border,
        className
      )}
    >
      <span className="relative flex h-1.5 w-1.5">
        {isExecuting && (
          <span
            className={cn(
              "animate-ping absolute inline-flex h-full w-full rounded-full opacity-75",
              config.dot
            )}
          />
        )}
        <span className={cn("relative inline-flex rounded-full h-1.5 w-1.5", config.dot)} />
      </span>
      {config.label}
    </span>
  );
}
