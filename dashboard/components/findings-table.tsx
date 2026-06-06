import type { Finding } from "@/lib/api";
import { RiskBadge, FindingTypeBadge } from "./risk-badge";

export function FindingsTable({ findings }: { findings: Finding[] }) {
  if (findings.length === 0) {
    return (
      <div className="text-center py-12 text-zinc-500">
        No findings yet. Run your agent with AgentLens installed to start seeing risks.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-zinc-800 text-zinc-500 text-xs uppercase tracking-wider">
            <th className="text-left py-3 px-4">Type</th>
            <th className="text-left py-3 px-4">Severity</th>
            <th className="text-left py-3 px-4">Status</th>
            <th className="text-left py-3 px-4">Details</th>
            <th className="text-left py-3 px-4">First Seen</th>
          </tr>
        </thead>
        <tbody>
          {findings.map((f) => (
            <tr key={f.id} className="border-b border-zinc-800/50 hover:bg-zinc-900/50">
              <td className="py-3 px-4"><FindingTypeBadge type={f.type} /></td>
              <td className="py-3 px-4"><RiskBadge severity={f.severity} /></td>
              <td className="py-3 px-4">
                <span className={`text-xs ${f.status === "open" ? "text-red-400" : "text-emerald-400"}`}>
                  {f.status}
                </span>
              </td>
              <td className="py-3 px-4 text-zinc-400 text-xs max-w-xs truncate">
                {f.detail ? JSON.stringify(f.detail).slice(0, 80) : "—"}
              </td>
              <td className="py-3 px-4 text-zinc-500 text-xs">
                {new Date(f.first_seen).toLocaleDateString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
