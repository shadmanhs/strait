import type { Agent } from "@/lib/api";

export function AgentCard({ agent }: { agent: Agent }) {
  const unusedCount = agent.capability_set.length - agent.used_capabilities.length;
  return (
    <div className="border border-zinc-800 rounded-lg p-4 bg-zinc-900/50 hover:border-zinc-700 transition-colors">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100">{agent.name}</h3>
          {agent.framework && (
            <span className="text-xs text-zinc-500 font-mono">{agent.framework}</span>
          )}
        </div>
        <span className="text-xs text-zinc-600">
          Last seen {new Date(agent.last_seen).toLocaleDateString()}
        </span>
      </div>

      <div className="grid grid-cols-3 gap-3 text-center mb-3">
        <div className="bg-zinc-900 rounded p-2">
          <div className="text-lg font-semibold text-emerald-400">{agent.capability_set.length}</div>
          <div className="text-[10px] text-zinc-500 uppercase tracking-wider">Granted</div>
        </div>
        <div className="bg-zinc-900 rounded p-2">
          <div className="text-lg font-semibold text-blue-400">{agent.used_capabilities.length}</div>
          <div className="text-[10px] text-zinc-500 uppercase tracking-wider">Used</div>
        </div>
        <div className="bg-zinc-900 rounded p-2">
          <div className={`text-lg font-semibold ${unusedCount > 0 ? "text-amber-400" : "text-zinc-600"}`}>
            {unusedCount}
          </div>
          <div className="text-[10px] text-zinc-500 uppercase tracking-wider">Unused</div>
        </div>
      </div>

      {agent.credentials.length > 0 && (
        <div className="border-t border-zinc-800 pt-2 mt-2">
          <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-1">Credentials</div>
          <div className="flex flex-wrap gap-1">
            {agent.credentials.map((c) => (
              <span key={c.id} className="text-xs px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 font-mono">
                {c.kind}:{c.fingerprint.slice(0, 8)}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
