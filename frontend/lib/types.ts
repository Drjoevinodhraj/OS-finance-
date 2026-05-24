export interface WorkflowMeta {
  name: string;
  description: string;
}

export interface WorkflowList {
  workflows: WorkflowMeta[];
  single_roles: WorkflowMeta[];
}

export interface StepRecord {
  step_id: string;
  description: string;
  status: string;
  error?: string;
}

export interface Checkpoint {
  gate: string;
  passed: boolean;
  message: string;
}

export interface ExecutionResult {
  workflow_id: string;
  workflow_name: string;
  status: string;
  duration_seconds?: number;
  message: string;
  step_records: StepRecord[];
  checkpoints: Checkpoint[];
  results: Record<string, Record<string, unknown>>;
  execution_log: string;
  completed_at: string;
}

export interface RunResponse {
  workflow_id: string;
  workflow_name: string;
  status: string;
  duration_seconds?: number;
  message: string;
}

export interface RunRequest {
  company?: string;
  ticker?: string;
  raw_csv?: string;
  extra_data?: Record<string, unknown>;
  mode?: string;
  role?: string;
  skip_steps?: string;
}
