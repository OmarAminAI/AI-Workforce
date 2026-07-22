import { AlertTriangle, CheckCircle2, FileText, Search, ShieldCheck } from "lucide-react";

import type { MissionResult } from "@/lib/api";

function record(value: unknown): Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function text(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function Content({ value }: { value: unknown }) {
  if (Array.isArray(value)) {
    return (
      <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-slate-300">
        {value.map((item, index) => (
          <li key={index}>{typeof item === "string" ? item : JSON.stringify(item)}</li>
        ))}
      </ul>
    );
  }
  return <p className="mt-1 whitespace-pre-wrap text-sm text-slate-300">{String(value ?? "")}</p>;
}

export function MissionResultPanel({ result }: { result: MissionResult }) {
  const research = record(result.task_outputs.research);
  const writer = record(result.task_outputs.write);
  const critic = record(result.task_outputs.review);
  const sections = Array.isArray(writer.sections) ? writer.sections : [];
  const findings = Array.isArray(research.findings) ? research.findings : [];
  const checks = record(critic.checks);
  const recommendations = Array.isArray(critic.recommendations) ? critic.recommendations : [];

  return (
    <section aria-label="Mission results" className="mb-6 space-y-4">
      <h2 className="text-sm font-semibold text-slate-200">Mission Results</h2>

      {Object.keys(writer).length > 0 && (
        <article className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-5">
          <div className="mb-4 flex items-center gap-2">
            <FileText size={16} className="text-indigo-400" />
            <h3 className="font-semibold text-white">{text(writer.title) ?? "Writer report"}</h3>
          </div>
          <div className="space-y-4">
            {sections.map((section, index) => {
              const item = record(section);
              return (
                <div key={index}>
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                    {text(item.heading) ?? `Section ${index + 1}`}
                  </h4>
                  <Content value={item.content} />
                </div>
              );
            })}
          </div>
        </article>
      )}

      {Object.keys(research).length > 0 && (
        <article className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-5">
          <div className="mb-3 flex items-center gap-2">
            <Search size={16} className="text-cyan-400" />
            <h3 className="font-semibold text-white">Research</h3>
          </div>
          {text(research.summary) && <p className="mb-3 text-sm text-slate-300">{text(research.summary)}</p>}
          <div className="space-y-3">
            {findings.map((finding, index) => {
              const item = record(finding);
              const source = text(item.source);
              return (
                <div key={index} className="rounded-lg border border-white/[0.05] p-3">
                  <p className="text-sm font-medium text-slate-200">
                    {text(item.title) ?? `Finding ${index + 1}`}
                  </p>
                  {text(item.snippet) && <p className="mt-1 text-sm text-slate-400">{text(item.snippet)}</p>}
                  {source && (
                    <p className="mt-2 break-all text-xs text-cyan-400">
                      {source.startsWith("http://") || source.startsWith("https://") ? (
                        <a href={source} target="_blank" rel="noreferrer" className="hover:underline">
                          {source}
                        </a>
                      ) : (
                        source
                      )}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </article>
      )}

      {Object.keys(critic).length > 0 && (
        <article className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-5">
          <div className="mb-3 flex items-center gap-2">
            <ShieldCheck size={16} className="text-emerald-400" />
            <h3 className="font-semibold text-white">Critic review</h3>
            {typeof critic.confidence_score === "number" && (
              <span className="ml-auto text-sm font-semibold text-emerald-400">
                {Math.round(critic.confidence_score * 100)}%
              </span>
            )}
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {Object.entries(checks).map(([name, passed]) => (
              <div key={name} className="flex items-center gap-2 text-sm text-slate-300">
                <CheckCircle2 size={14} className={passed ? "text-emerald-400" : "text-rose-400"} />
                <span>{name.replaceAll("_", " ")}</span>
              </div>
            ))}
          </div>
          {recommendations.length > 0 && (
            <div className="mt-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Recommendations</p>
              <Content value={recommendations} />
            </div>
          )}
        </article>
      )}

      {(result.failed_tasks.length > 0 || result.skipped_task_ids.length > 0) && (
        <article className="rounded-xl border border-rose-500/20 bg-rose-500/5 p-5">
          <div className="mb-3 flex items-center gap-2 text-rose-400">
            <AlertTriangle size={16} />
            <h3 className="font-semibold">Partial execution</h3>
          </div>
          {result.failed_tasks.map((failure) => (
            <div key={failure.task_id} className="mb-2 text-sm">
              <span className="font-medium text-slate-200">{failure.name}: </span>
              <span className="text-slate-400">{failure.error}</span>
            </div>
          ))}
          {result.skipped_task_ids.length > 0 && (
            <p className="text-sm text-slate-400">
              {result.skipped_task_ids.length} dependent task(s) skipped.
            </p>
          )}
        </article>
      )}

      <details className="rounded-xl border border-white/[0.06] bg-[#0E1422] p-4">
        <summary className="cursor-pointer text-sm font-medium text-slate-400">Raw JSON</summary>
        <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap break-words text-xs text-slate-400">
          {JSON.stringify(result, null, 2)}
        </pre>
      </details>
    </section>
  );
}
