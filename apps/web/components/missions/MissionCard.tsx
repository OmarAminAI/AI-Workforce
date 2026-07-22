import { cn, formatRelative } from "@/lib/utils";
import { type MissionSummary } from "@/lib/api";

const statusConfig: Record<
  string,
  { label: string; dot: string; badge: string }
> = {
  pending:   { label: "Pending",   dot: "bg-slate-400",  badge: "text-slate-400 bg-slate-400/10 border-slate-400/20" },
  queued:    { label: "Queued",    dot: "bg-cyan-400",   badge: "text-cyan-400 bg-cyan-400/10 border-cyan-400/20" },
  planning:  { label: "Planning",  dot: "bg-blue-400",   badge: "text-blue-400 bg-blue-400/10 border-blue-400/20" },
  running:   { label: "Running",   dot: "bg-amber-400",  badge: "text-amber-400 bg-amber-400/10 border-amber-400/20" },
  completed: { label: "Completed", dot: "bg-emerald-400",badge: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20" },
  failed:    { label: "Failed",    dot: "bg-rose-400",   badge: "text-rose-400 bg-rose-400/10 border-rose-400/20" },
  cancelled: { label: "Cancelled", dot: "bg-slate-500",  badge: "text-slate-500 bg-slate-500/10 border-slate-500/20" },
};

const priorityConfig: Record<string, string> = {
  low:      "text-slate-400",
  medium:   "text-blue-400",
  high:     "text-amber-400",
  critical: "text-rose-400",
};

interface MissionCardProps {
  mission: MissionSummary;
  onClick?: () => void;
}

export function MissionCard({ mission, onClick }: MissionCardProps) {
  const cfg = statusConfig[mission.status] ?? statusConfig.pending;
  const isRunning = ["queued", "planning", "running"].includes(mission.status);

  return (
    <button
      onClick={onClick}
      className="w-full text-left group rounded-xl border border-white/[0.06] bg-[#0E1422] p-4 transition-all duration-200 hover:border-white/[0.12] hover:bg-[#111827] hover:shadow-lg hover:shadow-black/20"
    >
      <div className="flex items-start justify-between gap-3">
        {/* Status dot */}
        <div className="mt-1 shrink-0">
          <div className="relative w-2.5 h-2.5">
            <div className={cn("w-2.5 h-2.5 rounded-full", cfg.dot)} />
            {isRunning && (
              <div className={cn("absolute inset-0 rounded-full animate-ping opacity-60", cfg.dot)} />
            )}
          </div>
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <p className="text-sm font-semibold text-white truncate group-hover:text-indigo-300 transition-colors">
              {mission.title}
            </p>
            <span
              className={cn(
                "shrink-0 inline-flex items-center text-[10px] font-medium px-2 py-0.5 rounded-full border",
                cfg.badge
              )}
            >
              {cfg.label}
            </span>
          </div>

          <div className="mt-2 flex items-center gap-4 flex-wrap">
            <span className={cn("text-xs font-medium capitalize", priorityConfig[mission.priority])}>
              {mission.priority}
            </span>
            {mission.confidence_score != null && (
              <span className="text-xs text-slate-500">
                Score: <span className="text-slate-300">{Math.round(mission.confidence_score * 100)}%</span>
              </span>
            )}
            {mission.cost_usd != null && (
              <span className="text-xs text-slate-500">
                ${mission.cost_usd.toFixed(4)}
              </span>
            )}
            <span className="text-xs text-slate-600 ml-auto">
              {formatRelative(mission.created_at)}
            </span>
          </div>
        </div>
      </div>
    </button>
  );
}
