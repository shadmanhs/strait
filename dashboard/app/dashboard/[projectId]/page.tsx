"use client";

import { useState, useRef } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  getExposureMap,
  triggerAnalysis,
  takeSnapshot,
  getLatestDiff,
  type ExposureMap,
  type Diff,
} from "@/lib/api";
import { AgentCard } from "@/components/agent-card";
import { FindingsTable } from "@/components/findings-table";
import { DiffView } from "@/components/diff-view";
import { RiskBadge } from "@/components/risk-badge";

type Tab = "exposure" | "findings" | "diff";

async function fetchData(projectId: string) {
  const exposure = await getExposureMap(projectId);
  let diff: Diff | null = null;
  try {
    diff = await getLatestDiff(projectId);
  } catch {
    // No diff yet
  }
  return { exposure, diff };
}

export default function ProjectDashboard() {
  const params = useParams();
  const projectId = params.projectId as string;

  const [tab, setTab] = useState<Tab>("exposure");
  const [exposure, setExposure] = useState<ExposureMap | null>(null);
  const [diff, setDiff] = useState<Diff | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const initRef = useRef<null | true>(null);

  // Lazy initialization pattern: https://react.dev/reference/react/useRef
  if (initRef.current == null) {
    initRef.current = true;
    fetchData(projectId)
      .then(({ exposure: exp, diff: d }) => {
        setExposure(exp);
        setDiff(d);
        setLoading(false);
      })
      .catch(() => {
        setError("Failed to load exposure data");
        setLoading(false);
      });
  }

  function refresh() {
    setLoading(true);
    setError(null);
    fetchData(projectId)
      .then(({ exposure: exp, diff: d }) => {
        setExposure(exp);
        setDiff(d);
        setLoading(false);
      })
      .catch(() => {
        setError("Failed to load exposure data");
        setLoading(false);
      });
  }

  async function handleAnalyze() {
    try {
      const result = await triggerAnalysis(projectId);
      alert(`Analysis complete: ${result.findings_created} new finding(s)`);
      refresh();
    } catch {
      alert("Analysis failed");
    }
  }

  async function handleSnapshot() {
    try {
      await takeSnapshot(projectId);
      alert("Snapshot created");
      refresh();
    } catch {
      alert("Snapshot failed");
    }
  }

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <div className="text-zinc-500 text-sm">Loading exposure map...</div>
      </div>
    );
  }

  if (error || !exposure) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <div className="text-red-400 text-sm">{error || "Unknown error"}</div>
      </div>
    );
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: "exposure", label: "Exposure Map" },
    { id: "findings", label: `Findings (${exposure.findings.length})` },
    { id: "diff", label: "Changes" },
  ];

  return (
    <div className="flex flex-col flex-1 px-4 py-8 font-sans max-w-6xl mx-auto w-full">
      {/* Header */}
      <div className="mb-8">
        <Link href="/" className="text-[10px] text-zinc-500 uppercase tracking-[0.12em] mb-2 inline-block hover:text-zinc-400">
          &larr; AgentLens
        </Link>
        <h1 className="text-xl font-light tracking-tight text-zinc-100 mb-4">
          Exposure Map
        </h1>

        {/* Risk summary */}
        <div className="flex gap-4 mb-4">
          {Object.entries(exposure.risk_summary).map(([severity, count]) => (
            <div key={severity} className="flex items-center gap-2">
              <RiskBadge severity={severity} />
              <span className="text-sm text-zinc-400">{count}</span>
            </div>
          ))}
        </div>

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={handleAnalyze}
            className="px-3 py-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 rounded transition-colors"
          >
            Run Analysis
          </button>
          <button
            onClick={handleSnapshot}
            className="px-3 py-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 rounded transition-colors"
          >
            Take Snapshot
          </button>
          <button
            onClick={refresh}
            className="px-3 py-1.5 text-xs bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 rounded transition-colors"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-0 border-b border-zinc-800 mb-6">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-4 py-2.5 text-sm border-b-2 transition-colors ${
              tab === t.id
                ? "border-emerald-400 text-emerald-400"
                : "border-transparent text-zinc-500 hover:text-zinc-300"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Content */}
      {tab === "exposure" && (
        <div>
          <div className="grid grid-cols-3 gap-4 mb-6">
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 text-center">
              <div className="text-2xl font-semibold text-zinc-100">{exposure.agents.length}</div>
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider mt-1">Agents</div>
            </div>
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 text-center">
              <div className="text-2xl font-semibold text-zinc-100">{exposure.credentials.length}</div>
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider mt-1">Credentials</div>
            </div>
            <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 text-center">
              <div className="text-2xl font-semibold text-amber-400">
                {exposure.findings.filter((f) => f.status === "open").length}
              </div>
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider mt-1">Open Risks</div>
            </div>
          </div>

          {exposure.agents.length === 0 ? (
            <div className="text-center py-12">
              <div className="text-zinc-500 text-sm mb-4">No agents detected yet.</div>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-4 max-w-md mx-auto">
                <div className="text-xs text-zinc-400 mb-2">Add to your agent code:</div>
                <pre className="text-xs text-emerald-400 font-mono">
{`import agentlens
agentlens.init(api_key="al_...")`}
                </pre>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {exposure.agents.map((agent) => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "findings" && <FindingsTable findings={exposure.findings} />}

      {tab === "diff" && <DiffView diff={diff} />}
    </div>
  );
}
