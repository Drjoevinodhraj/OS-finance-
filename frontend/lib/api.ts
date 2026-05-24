import type { WorkflowList, RunRequest, RunResponse, ExecutionResult } from './types';

const BASE = '/api';

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${body}`);
  }
  return res.json();
}

export function listWorkflows(): Promise<WorkflowList> {
  return fetchJson(`${BASE}/workflows`);
}

export function runWorkflow(name: string, req: RunRequest): Promise<RunResponse> {
  return fetchJson(`${BASE}/workflows/${encodeURIComponent(name)}/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
}

export function getResult(workflowId: string): Promise<ExecutionResult> {
  return fetchJson(`${BASE}/results/${workflowId}`);
}

export function listResults(): Promise<{ workflow_id: string; workflow_name: string; status: string; completed_at: string }[]> {
  return fetchJson(`${BASE}/results`);
}
