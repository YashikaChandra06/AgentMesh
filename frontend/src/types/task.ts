export interface StepState {
  step: number;
  key: string;
  label: string;
  status: 'pending' | 'in_progress' | 'completed' | 'verified' | 'failed';
  detail?: string;
  updated_at?: string;
}

export interface AssignedAgent {
  agent_id: string;
  name: string;
  role: string;
  status: string;
  match_score: number;
  composite_score: number;
  matched_capabilities: string[];
  selection_reason: string;
  reputation_score: number;
}

export interface DiscoveryResult {
  id: string;
  task_id?: string | null;
  required_capabilities: string[];
  matched_agents: Array<{
    agent_id: string;
    name: string;
    role: string;
    status: string;
    identity_status: string;
    public_fingerprint: string;
    capabilities: string[];
    permissions: string[];
    reputation_score: number;
    match_score: number;
    composite_score: number;
    matched_capabilities: string[];
    selection_reason: string;
  }>;
  rejected_agents: Array<{
    agent_id: string;
    name: string;
    role: string;
    status: string;
    identity_status: string;
    reputation_score: number;
    match_score: number;
    composite_score: number;
    matched_capabilities: string[];
    rejection_reason: string;
  }>;
  algorithm_notes: string;
  created_at: string;
}

export interface Finding {
  title: string;
  severity: 'info' | 'low' | 'medium' | 'high' | 'critical';
  status: string;
  detail: string;
  evidence?: string;
}

export interface TaskContribution {
  id: string;
  agent_id: string;
  agent_name: string;
  stage: string;
  verdict: string;
  confidence: number;
  summary: string;
  findings: Finding[];
  evidence_refs: string[];
  signature_preview: string;
  signature_verified: boolean;
  reasoning_source: string;
  created_at: string;
}

export interface VerificationResult {
  id: string;
  agent_id: string;
  agent_name: string;
  contribution_id?: string | null;
  passed: boolean;
  score: number;
  checks: Array<{ check: string; passed: boolean; detail: string }>;
  failed_checks: string[];
  failure_classification?: string | null;
  summary: string;
  created_at: string;
}

export interface AgentMessageItem {
  id: string;
  sender_id: string;
  sender_name?: string;
  claimed_sender_id: string;
  recipient_id: string;
  recipient_name?: string;
  message_type: string;
  content: string;
  payload_hash?: string;
  signature_verified: boolean;
  verification_status: string;
  rejection_reason?: string | null;
  created_at: string;
}

export interface TaskSummary {
  id: string;
  title: string;
  description: string;
  required_capabilities: string[];
  extracted_capabilities: string[];
  priority: 'low' | 'medium' | 'high' | 'critical';
  constraints: string;
  expected_output: string;
  status: string;
  current_step: number;
  total_steps: number;
  step_states: StepState[];
  final_decision?: string | null;
  final_summary?: string | null;
  human_approval_status: 'pending' | 'approved' | 'rejected';
  human_reviewer?: string | null;
  human_notes?: string | null;
  assigned_agents: AssignedAgent[];
  is_synthetic: boolean;
  created_by: string;
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  updated_at: string;
}

export interface TaskDetail extends TaskSummary {
  evidence_payload: Record<string, unknown>;
  discovery_result?: DiscoveryResult | null;
  contributions: TaskContribution[];
  verifications: VerificationResult[];
  messages: AgentMessageItem[];
  reputation_events: Array<{
    id: string;
    agent_id: string;
    agent_name: string;
    event_type: string;
    previous_score: number;
    delta: number;
    new_score: number;
    reason: string;
    evidence_ref: string;
    verification_status: string;
    created_at: string;
  }>;
}

export interface TaskCreateInput {
  title: string;
  description: string;
  required_capabilities: string[];
  priority: 'low' | 'medium' | 'high' | 'critical';
  constraints: string;
  expected_output: string;
  evidence_payload: Record<string, unknown>;
  auto_discover?: boolean;
}
