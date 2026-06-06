const severityConfig: Record<string, { bg: string; text: string; label: string }> = {
  critical: { bg: "bg-red-500/10", text: "text-red-400", label: "Critical" },
  high: { bg: "bg-orange-500/10", text: "text-orange-400", label: "High" },
  medium: { bg: "bg-amber-500/10", text: "text-amber-400", label: "Medium" },
  low: { bg: "bg-blue-500/10", text: "text-blue-400", label: "Low" },
};

export function RiskBadge({ severity }: { severity: string }) {
  const config = severityConfig[severity] || severityConfig.low;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${config.bg} ${config.text}`}>
      {config.label}
    </span>
  );
}

const typeLabels: Record<string, string> = {
  over_scoped: "Over-Scoped",
  shared_credential: "Shared Credential",
  long_lived: "Long-Lived Token",
  secret_in_prompt: "Secret in Prompt",
  unused_sensitive: "Unused Sensitive",
};

export function FindingTypeBadge({ type }: { type: string }) {
  const label = typeLabels[type] || type;
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-zinc-800 text-zinc-300 border border-zinc-700">
      {label}
    </span>
  );
}
