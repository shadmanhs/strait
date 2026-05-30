const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

// ── Types ──

export interface Project {
  id: string;
  name: string;
  api_key_prefix: string;
  created_at: string;
}

export interface ProjectWithKey extends Project {
  api_key: string;
}

export interface Agent {
  id: string;
  name: string;
  framework: string | null;
  first_seen: string;
  last_seen: string;
  credentials: Credential[];
  capability_set: string[];
  used_capabilities: string[];
}

export interface Credential {
  id: string;
  fingerprint: string;
  kind: string;
  scopes: string[] | null;
  expiry: string | null;
  first_seen: string;
  last_seen: string;
}

export interface Finding {
  id: string;
  type: string;
  severity: string;
  detail: Record<string, unknown> | null;
  agent_id: string | null;
  credential_id: string | null;
  status: string;
  first_seen: string;
  created_at: string;
}

export interface ExposureMap {
  project_id: string;
  agents: Agent[];
  credentials: Credential[];
  findings: Finding[];
  risk_summary: Record<string, number>;
}

export interface Snapshot {
  id: string;
  version_marker: string;
  timestamp: string;
  exposure_blob: Record<string, unknown>;
}

export interface Diff {
  id: string;
  from_snapshot_id: string;
  to_snapshot_id: string;
  added: string[] | null;
  removed: string[] | null;
  new_findings: string[] | null;
  resolved_findings: string[] | null;
  summary: Record<string, unknown> | null;
}

// ── API functions ──

export async function createProject(name: string): Promise<ProjectWithKey> {
  return apiFetch("/v1/projects", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export async function listProjects(): Promise<Project[]> {
  return apiFetch("/v1/projects");
}

export async function getExposureMap(projectId: string): Promise<ExposureMap> {
  return apiFetch(`/v1/projects/${projectId}/exposure`);
}

export async function getFindings(projectId: string): Promise<Finding[]> {
  return apiFetch(`/v1/projects/${projectId}/findings`);
}

export async function triggerAnalysis(projectId: string): Promise<{ findings_created: number }> {
  return apiFetch(`/v1/projects/${projectId}/analyze`, { method: "POST" });
}

export async function takeSnapshot(projectId: string, versionMarker?: string): Promise<Snapshot> {
  const params = versionMarker ? `?version_marker=${encodeURIComponent(versionMarker)}` : "";
  return apiFetch(`/v1/projects/${projectId}/snapshots${params}`, { method: "POST" });
}

export async function listSnapshots(projectId: string): Promise<Snapshot[]> {
  return apiFetch(`/v1/projects/${projectId}/snapshots`);
}

export async function getLatestDiff(projectId: string): Promise<Diff> {
  return apiFetch(`/v1/projects/${projectId}/diffs/latest`);
}
