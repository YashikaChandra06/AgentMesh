export interface Agent {
  id: string;
  name: string;
  role: string;
  owner: string;
  description: string;
  responsibilities: string[];
  capabilities: string[];
  permissions: string[];
  public_fingerprint: string;
  identity_status: 'verified' | 'pending' | 'revoked';
  status: 'active' | 'suspended' | 'malicious';
  is_synthetic: boolean;
  reputation_score: number;
  completed_tasks: number;
  failed_tasks: number;
  success_rate: number;
  total_verifications_passed: number;
  created_at: string;
  updated_at: string;
  last_active_at?: string | null;
}

export interface AgentCreateInput {
  id?: string;
  name: string;
  role: string;
  owner: string;
  description: string;
  responsibilities: string[];
  capabilities: string[];
  permissions: string[];
  identity_status?: 'verified' | 'pending' | 'revoked';
}

export interface AgentHistory {
  agent: Agent;
  reputation_history: Array<{
    id: string;
    task_id?: string | null;
    event_type: string;
    previous_score: number;
    delta: number;
    new_score: number;
    reason: string;
    evidence_ref: string;
    verification_status: string;
    created_at: string;
  }>;
  assignments: Array<{
    id: string;
    task_id: string;
    assigned_role: string;
    match_score: number;
    composite_score: number;
    status: string;
    selection_reason: string;
    started_at?: string | null;
    completed_at?: string | null;
  }>;
  messages: Array<{
    id: string;
    task_id?: string | null;
    sender_id: string;
    claimed_sender_id: string;
    recipient_id: string;
    message_type: string;
    content: string;
    verification_status: string;
    signature_verified: boolean;
    rejection_reason?: string | null;
    created_at: string;
  }>;
  security_events: Array<{
    id: string;
    attack_type: string;
    severity: string;
    detection_status: string;
    title: string;
    reputation_impact: number;
    created_at: string;
  }>;
}
