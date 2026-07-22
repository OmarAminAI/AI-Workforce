"use client";

import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  type NodeTypes,
  type Node,
  type Edge,
  Position,
  Handle,
} from "reactflow";
import "reactflow/dist/style.css";
import { cn } from "@/lib/utils";
import { type TaskSummary } from "@/lib/api";

// ─── Custom Task Node ──────────────────────────────────────────────────────────

const statusStyles: Record<string, { border: string; glow: string; dot: string }> = {
  pending:   { border: "border-slate-600",  glow: "", dot: "bg-slate-500" },
  queued:    { border: "border-slate-500",  glow: "", dot: "bg-slate-400" },
  running:   { border: "border-amber-500",  glow: "shadow-amber-500/20 shadow-lg", dot: "bg-amber-400" },
  completed: { border: "border-emerald-500",glow: "shadow-emerald-500/20 shadow-lg", dot: "bg-emerald-400" },
  failed:    { border: "border-rose-500",   glow: "shadow-rose-500/20 shadow-lg", dot: "bg-rose-400" },
  retrying:  { border: "border-purple-500", glow: "shadow-purple-500/20 shadow-lg", dot: "bg-purple-400" },
};

const agentIcons: Record<string, string> = {
  planner:    "🧠",
  research:   "🔍",
  writer:     "✍️",
  critic:     "⚖️",
  supervisor: "🎯",
};

function TaskNode({ data }: { data: TaskSummary & { label: string } }) {
  const s = statusStyles[data.status] ?? statusStyles.pending;
  return (
    <div
      className={cn(
        "min-w-[160px] rounded-xl border bg-[#0E1422] px-4 py-3 transition-all",
        s.border,
        s.glow
      )}
    >
      <Handle type="target" position={Position.Top} className="!bg-slate-600 !border-slate-500" />
      <div className="flex items-center gap-2 mb-1.5">
        <span className="text-base">{agentIcons[data.agent_type ?? ""] ?? "🤖"}</span>
        <span className="text-xs font-semibold text-white truncate max-w-[110px]">{data.name}</span>
      </div>
      <div className="flex items-center gap-1.5">
        <div className={cn("w-1.5 h-1.5 rounded-full", s.dot)} />
        <span className="text-[10px] text-slate-400 capitalize">{data.status}</span>
        {data.retry_count > 0 && (
          <span className="ml-auto text-[10px] text-purple-400">↺ {data.retry_count}</span>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} className="!bg-slate-600 !border-slate-500" />
    </div>
  );
}

const nodeTypes: NodeTypes = { task: TaskNode };

// ─── Main Graph Component ──────────────────────────────────────────────────────

interface TaskGraphProps {
  tasks: TaskSummary[];
}

function buildGraph(tasks: TaskSummary[]): { nodes: Node[]; edges: Edge[] } {
  const sorted = [...tasks].sort((a, b) => a.order - b.order);

  const nodes: Node[] = sorted.map((task, i) => ({
    id: task.id,
    type: "task",
    position: { x: (i % 4) * 220, y: Math.floor(i / 4) * 160 },
    data: { ...task, label: task.name },
  }));

  const edges: Edge[] = [];
  for (const task of sorted) {
    for (const depId of task.depends_on) {
      edges.push({
        id: `${depId}-${task.id}`,
        source: depId,
        target: task.id,
        style: { stroke: "rgba(99,102,241,0.5)", strokeWidth: 1.5 },
        animated: task.status === "running",
      });
    }
  }

  return { nodes, edges };
}

export function TaskGraph({ tasks }: TaskGraphProps) {
  const { nodes, edges } = buildGraph(tasks);

  return (
    <div className="w-full h-96 rounded-xl border border-white/[0.06] bg-[#080B14] overflow-hidden">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.3 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="rgba(255,255,255,0.03)" gap={24} />
        <Controls
          showInteractive={false}
          className="[&>button]:bg-[#0E1422] [&>button]:border-white/10 [&>button]:text-slate-400"
        />
        <MiniMap
          nodeColor={(n) => {
            const status = (n.data as TaskSummary).status;
            const color: Record<string, string> = {
              completed: "#10B981",
              running: "#F59E0B",
              failed: "#EF4444",
            };
            return color[status] ?? "#334155";
          }}
          maskColor="rgba(8,11,20,0.8)"
          style={{ background: "#0A0D18", border: "1px solid rgba(255,255,255,0.06)" }}
        />
      </ReactFlow>
    </div>
  );
}
