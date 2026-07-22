import { cn } from "@/lib/utils";

interface StatsCardProps {
  label: string;
  value: string | number;
  sub?: string;
  icon: React.ReactNode;
  trend?: { value: string; positive: boolean };
  accent?: "indigo" | "emerald" | "amber" | "rose" | "blue";
}

const accentClasses = {
  indigo: "from-indigo-500/20 to-indigo-500/5 border-indigo-500/20 [--icon-bg:rgba(99,102,241,0.15)] [--icon-color:#818CF8]",
  emerald: "from-emerald-500/20 to-emerald-500/5 border-emerald-500/20 [--icon-bg:rgba(16,185,129,0.15)] [--icon-color:#34D399]",
  amber:   "from-amber-500/20 to-amber-500/5 border-amber-500/20 [--icon-bg:rgba(245,158,11,0.15)] [--icon-color:#FBBF24]",
  rose:    "from-rose-500/20 to-rose-500/5 border-rose-500/20 [--icon-bg:rgba(239,68,68,0.15)] [--icon-color:#FB7185]",
  blue:    "from-blue-500/20 to-blue-500/5 border-blue-500/20 [--icon-bg:rgba(59,130,246,0.15)] [--icon-color:#60A5FA]",
};

export function StatsCard({ label, value, sub, icon, trend, accent = "indigo" }: StatsCardProps) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-xl border bg-gradient-to-br p-5 transition-all duration-200 hover:scale-[1.01]",
        accentClasses[accent]
      )}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">{label}</p>
          <p className="mt-2 text-3xl font-bold text-white tracking-tight">{value}</p>
          {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
          {trend && (
            <span
              className={cn(
                "mt-2 inline-flex items-center text-xs font-medium px-2 py-0.5 rounded-full",
                trend.positive
                  ? "text-emerald-400 bg-emerald-400/10"
                  : "text-rose-400 bg-rose-400/10"
              )}
            >
              {trend.positive ? "↑" : "↓"} {trend.value}
            </span>
          )}
        </div>
        <div
          className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0"
          style={{ background: "var(--icon-bg)", color: "var(--icon-color)" }}
        >
          {icon}
        </div>
      </div>

      {/* Decorative corner glow */}
      <div
        className="absolute -bottom-4 -right-4 w-24 h-24 rounded-full opacity-20 blur-2xl"
        style={{ background: "var(--icon-color)" }}
      />
    </div>
  );
}
