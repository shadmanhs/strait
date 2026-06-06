"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createProject, listProjects, type Project } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [newKey, setNewKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const data = await listProjects();
      setProjects(data);
      setLoaded(true);
    } catch {
      setError("Could not connect to backend. Is the API running?");
      setLoaded(true);
    }
  }

  if (!loaded) {
    load();
  }

  async function handleCreate() {
    if (!name.trim()) return;
    setCreating(true);
    setError(null);
    try {
      const proj = await createProject(name.trim());
      setNewKey(proj.api_key);
      setName("");
      load();
    } catch {
      setError("Failed to create project");
    }
    setCreating(false);
  }

  return (
    <div className="flex flex-col flex-1 items-center px-4 py-16 font-sans">
      <div className="w-full max-w-3xl">
        <div className="mb-12">
          <div className="text-[10px] text-zinc-500 uppercase tracking-[0.12em] mb-2">
            AgentLens
          </div>
          <h1 className="text-2xl font-light tracking-tight text-zinc-100 mb-2">
            Read-only agent exposure, in two lines
          </h1>
          <p className="text-sm text-zinc-500 max-w-lg">
            See what your AI agents can reach. Add two lines to your agent code and within
            a minute see every agent, the identity it runs as, what it can reach, and where
            it is exposed.
          </p>
        </div>

        {newKey && (
          <div className="border border-emerald-800/50 bg-emerald-900/20 rounded-lg p-4 mb-6">
            <div className="text-xs text-emerald-400 uppercase tracking-wider mb-2">
              Your API Key — copy it now, it won&apos;t be shown again
            </div>
            <code className="text-sm text-emerald-300 font-mono break-all">{newKey}</code>
            <div className="mt-3 text-xs text-zinc-400">
              <pre className="bg-zinc-900 rounded p-3 overflow-x-auto">
{`import agentlens
agentlens.init(api_key="${newKey}")`}
              </pre>
            </div>
            <button
              onClick={() => setNewKey(null)}
              className="mt-3 text-xs text-zinc-500 hover:text-zinc-300 transition-colors"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="border border-zinc-800 rounded-lg p-4 mb-8">
          <div className="text-xs text-zinc-500 uppercase tracking-wider mb-3">
            Create a project
          </div>
          <div className="flex gap-3">
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleCreate()}
              placeholder="Project name..."
              className="flex-1 bg-zinc-900 border border-zinc-800 rounded px-3 py-2 text-sm text-zinc-100 placeholder-zinc-600 focus:outline-none focus:border-zinc-600"
            />
            <button
              onClick={handleCreate}
              disabled={creating || !name.trim()}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:bg-zinc-800 disabled:text-zinc-600 text-sm font-medium rounded transition-colors"
            >
              {creating ? "Creating..." : "Create"}
            </button>
          </div>
          {error && <p className="text-sm text-red-400 mt-2">{error}</p>}
        </div>

        <div className="text-xs text-zinc-500 uppercase tracking-wider mb-3">
          Projects
        </div>
        {!loaded ? (
          <div className="text-sm text-zinc-600">Loading...</div>
        ) : projects.length === 0 ? (
          <div className="text-sm text-zinc-600 text-center py-8">
            No projects yet. Create one above to get started.
          </div>
        ) : (
          <div className="space-y-2">
            {projects.map((p) => (
              <button
                key={p.id}
                onClick={() => router.push(`/dashboard/${p.id}`)}
                className="w-full text-left border border-zinc-800 rounded-lg p-4 hover:border-zinc-700 transition-colors"
              >
                <div className="flex justify-between items-center">
                  <div>
                    <div className="text-sm font-medium text-zinc-100">{p.name}</div>
                    <div className="text-xs text-zinc-500 font-mono mt-1">{p.api_key_prefix}</div>
                  </div>
                  <div className="text-xs text-zinc-600">
                    {new Date(p.created_at).toLocaleDateString()}
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
