import type { Diff } from "@/lib/api";

export function DiffView({ diff }: { diff: Diff | null }) {
  if (!diff) {
    return (
      <div className="text-center py-12 text-zinc-500">
        Take at least two snapshots to see a diff.
      </div>
    );
  }

  const summary = diff.summary as Record<string, number> | null;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
        {summary && Object.entries(summary).map(([key, value]) => (
          <div key={key} className="bg-zinc-900 border border-zinc-800 rounded-lg p-3 text-center">
            <div className={`text-xl font-semibold ${value > 0 ? "text-amber-400" : "text-zinc-600"}`}>
              {value}
            </div>
            <div className="text-[10px] text-zinc-500 uppercase tracking-wider mt-1">
              {key.replace(/_/g, " ")}
            </div>
          </div>
        ))}
      </div>

      {diff.added && diff.added.length > 0 && (
        <div className="border border-emerald-900/50 rounded-lg p-4">
          <h4 className="text-xs text-emerald-400 uppercase tracking-wider mb-2">Added</h4>
          <div className="space-y-1">
            {diff.added.map((item, i) => (
              <div key={i} className="text-sm text-zinc-300 font-mono flex items-center gap-2">
                <span className="text-emerald-400">+</span> {item}
              </div>
            ))}
          </div>
        </div>
      )}

      {diff.removed && diff.removed.length > 0 && (
        <div className="border border-red-900/50 rounded-lg p-4">
          <h4 className="text-xs text-red-400 uppercase tracking-wider mb-2">Removed</h4>
          <div className="space-y-1">
            {diff.removed.map((item, i) => (
              <div key={i} className="text-sm text-zinc-300 font-mono flex items-center gap-2">
                <span className="text-red-400">-</span> {item}
              </div>
            ))}
          </div>
        </div>
      )}

      {diff.new_findings && diff.new_findings.length > 0 && (
        <div className="border border-amber-900/50 rounded-lg p-4">
          <h4 className="text-xs text-amber-400 uppercase tracking-wider mb-2">New Findings</h4>
          <div className="text-sm text-zinc-400">{diff.new_findings.length} new risk(s) detected</div>
        </div>
      )}

      {diff.resolved_findings && diff.resolved_findings.length > 0 && (
        <div className="border border-emerald-900/50 rounded-lg p-4">
          <h4 className="text-xs text-emerald-400 uppercase tracking-wider mb-2">Resolved</h4>
          <div className="text-sm text-zinc-400">{diff.resolved_findings.length} risk(s) resolved</div>
        </div>
      )}
    </div>
  );
}
