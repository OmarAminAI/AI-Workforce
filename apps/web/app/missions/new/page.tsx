"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { ArrowLeft, Zap } from "lucide-react";
import { api, type MissionCreate, type MissionPriority } from "@/lib/api";
import { cn } from "@/lib/utils";

const priorities: MissionPriority[] = ["low", "medium", "high", "critical"];

const priorityStyles: Record<MissionPriority, string> = {
  low:      "border-slate-600 text-slate-400",
  medium:   "border-blue-500/50 text-blue-400",
  high:     "border-amber-500/50 text-amber-400",
  critical: "border-rose-500/50 text-rose-400",
};

export default function NewMissionPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [form, setForm] = useState<MissionCreate>({
    title: "",
    objective: "",
    description: "",
    priority: "medium",
  });

  const mutation = useMutation({
    mutationFn: api.missions.create,
    onSuccess: (mission) => {
      queryClient.invalidateQueries({ queryKey: ["missions"] });
      router.push(`/missions/${mission.id}`);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    mutation.mutate(form);
  };

  return (
    <div className="h-full overflow-auto">
      <div className="max-w-2xl mx-auto px-6 py-8">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-slate-400 hover:text-slate-200 text-sm mb-6 transition-colors"
        >
          <ArrowLeft size={16} />
          Back
        </button>

        <div className="mb-8">
          <h1 className="text-2xl font-bold text-white">New Mission</h1>
          <p className="text-slate-400 text-sm mt-1">
            Define your mission and the AI will plan and execute it automatically.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Title */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Mission Title <span className="text-rose-400">*</span>
            </label>
            <input
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g. Research the impact of AI on software development"
              className="w-full px-4 py-3 rounded-xl bg-white/[0.04] border border-white/[0.08] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-indigo-500/50 focus:bg-white/[0.06] text-sm transition-all"
            />
          </div>

          {/* Objective */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Objective <span className="text-rose-400">*</span>
            </label>
            <textarea
              required
              minLength={10}
              rows={4}
              value={form.objective}
              onChange={(e) => setForm({ ...form, objective: e.target.value })}
              placeholder="Describe in detail what you want the AI agents to accomplish..."
              className="w-full px-4 py-3 rounded-xl bg-white/[0.04] border border-white/[0.08] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-indigo-500/50 focus:bg-white/[0.06] text-sm transition-all resize-none"
            />
          </div>

          {/* Description */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Additional Context <span className="text-slate-600">(optional)</span>
            </label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Any extra context, constraints, or requirements..."
              className="w-full px-4 py-3 rounded-xl bg-white/[0.04] border border-white/[0.08] text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-indigo-500/50 focus:bg-white/[0.06] text-sm transition-all resize-none"
            />
          </div>

          {/* Priority */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-2">Priority</label>
            <div className="flex gap-2">
              {priorities.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => setForm({ ...form, priority: p })}
                  className={cn(
                    "flex-1 py-2 rounded-lg border text-xs font-medium capitalize transition-all",
                    form.priority === p
                      ? `${priorityStyles[p]} bg-white/[0.06]`
                      : "border-white/[0.06] text-slate-600 hover:border-white/[0.1] hover:text-slate-400"
                  )}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          {/* Submit */}
          {mutation.error && (
            <p className="text-xs text-rose-400 bg-rose-500/10 px-3 py-2 rounded-lg border border-rose-500/20">
              {String((mutation.error as Error).message)}
            </p>
          )}

          <button
            type="submit"
            disabled={mutation.isPending}
            className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-indigo-500 hover:bg-indigo-600 text-white font-medium text-sm transition-all shadow-lg shadow-indigo-500/25 hover:shadow-indigo-500/40 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {mutation.isPending ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Launching mission...
              </>
            ) : (
              <>
                <Zap size={16} />
                Launch Mission
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
