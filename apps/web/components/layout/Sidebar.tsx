"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Zap,
  ListTodo,
  Brain,
  Wrench,
  BarChart3,
  Settings,
  ChevronRight,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { api, type HealthResponse } from "@/lib/api";

const navItems = [
  { label: "Dashboard", href: "/", icon: LayoutDashboard, available: true },
  { label: "Missions", href: "/missions", icon: Zap, available: true },
  { label: "Tasks", href: "/tasks", icon: ListTodo, available: false },
  { label: "Memory", href: "/memory", icon: Brain, available: false },
  { label: "Tools", href: "/tools", icon: Wrench, available: false },
  { label: "Analytics", href: "/analytics", icon: BarChart3, available: false },
];

export function Sidebar() {
  const pathname = usePathname();
  const { data: health } = useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: api.health.get,
    refetchInterval: 10_000,
    retry: false,
  });
  const workerActive = health?.checks.worker === "ok";

  return (
    <aside className="w-60 h-screen flex flex-col shrink-0 border-r border-white/[0.06] bg-[#0A0D18]">
      {/* Logo */}
      <div className="flex items-center gap-3 px-5 py-5 border-b border-white/[0.06]">
        <div className="w-8 h-8 rounded-lg bg-indigo-500 flex items-center justify-center shadow-lg shadow-indigo-500/30">
          <Zap size={16} className="text-white" />
        </div>
        <div>
          <p className="text-sm font-semibold text-white leading-none">AI Workforce</p>
          <p className="text-[10px] text-slate-500 mt-0.5">Runtime OS</p>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {navItems.map(({ label, href, icon: Icon, available }) => {
          const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
          if (!available) {
            return (
              <div
                key={href}
                aria-disabled="true"
                className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-slate-600"
              >
                <Icon size={16} className="shrink-0 text-slate-700" />
                {label}
                <span className="ml-auto rounded bg-white/[0.04] px-1.5 py-0.5 text-[9px] uppercase tracking-wide">
                  Soon
                </span>
              </div>
            );
          }
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 group",
                active
                  ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/20"
                  : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
              )}
            >
              <Icon
                size={16}
                className={cn(
                  "shrink-0 transition-colors",
                  active ? "text-indigo-400" : "text-slate-500 group-hover:text-slate-300"
                )}
              />
              {label}
              {active && <ChevronRight size={12} className="ml-auto text-indigo-400/60" />}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-3 pb-4 border-t border-white/[0.06] pt-3">
        <div
          aria-disabled="true"
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-slate-600"
        >
          <Settings size={16} className="text-slate-700" />
          Settings
          <span className="ml-auto rounded bg-white/[0.04] px-1.5 py-0.5 text-[9px] uppercase tracking-wide">
            Soon
          </span>
        </div>
        <div
          className={cn(
            "mt-3 mx-2 px-3 py-2 rounded-lg border",
            workerActive
              ? "bg-emerald-500/10 border-emerald-500/20"
              : "bg-amber-500/10 border-amber-500/20"
          )}
        >
          <div className="flex items-center gap-2">
            <div className="relative w-2 h-2">
              <div className={cn("w-2 h-2 rounded-full", workerActive ? "bg-emerald-400" : "bg-amber-400")} />
              {workerActive && (
                <div className="absolute inset-0 rounded-full bg-emerald-400 animate-ping opacity-60" />
              )}
            </div>
            <span className={cn("text-xs font-medium", workerActive ? "text-emerald-400" : "text-amber-400")}>
              {workerActive ? "Runtime Active" : "Runtime Unavailable"}
            </span>
          </div>
        </div>
      </div>
    </aside>
  );
}
