import type { Agent } from './agent';
import type { AgentMessageItem, TaskSummary } from './task';

export interface SecurityEvent {
  id: string;
  attack_type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  detection_status: string;
  attacker_id: string;
  claimed_id?: string | null;
  target_agent_id?: string | null;
  task_id?: string | null;
  title: string;
  description: string;
  defense_action: string;
  reputation_impact: number;
  attributed: boolean;
  evidence: Record<string, unknown>;
  audit_event_id?: string | null;
  created_at: string;
}

export interface AttackResult {
  attack_type: string;
  title: string;
  blocked: boolean;
  detection_status: string;
  attacker_id: string;
  claimed_id?: string | null;
  target_agent_id?: string | null;
  task_id?: string | null;
  reputation_impact: number;
  defense_summary: string;
  details: Record<string, unknown>;
  security_event: SecurityEvent;
  audit_event_id: string;
}

export interface RunAllAttacksResult {
  executed_at: string;
  total_attacks: number;
  blocked_count: number;
  all_defended: boolean;
  results: AttackResult[];
  summary: string;
}

export interface AuditLog {
  id: string;
  timestamp: string;
  event_type: string;
  category: string;
  actor: string;
  target: string;
  description: string;
  outcome: string;
  related_task_id?: string | null;
  evidence_ref: string;
  details: Record<string, unknown>;
}

export interface AuditListResponse {
  total: number;
  items: AuditLog[];
}

export interface ReputationRanking {
  rank: number;
  agent_id: string;
  name: string;
  role: string;
  status: string;
  identity_status: string;
  is_synthetic: boolean;
  reputation_score: number;
  previous_score: number;
  net_change: number;
  completed_tasks: number;
  failed_tasks: number;
  success_rate: number;
  total_events: number;
  accepted_reviews: number;
  rejected_reviews: number;
}

export interface ReputationEventItem {
  id: string;
  agent_id: string;
  agent_name?: string | null;
  task_id?: string | null;
  event_type: string;
  previous_score: number;
  delta: number;
  new_score: number;
  reason: string;
  evidence_ref: string;
  verification_status: string;
  created_at: string;
}

export interface ReviewRecord {
  id: string;
  task_id: string;
  reviewer_id: string;
  target_agent_id: string;
  rating: number;
  comment: string;
  provenance_fingerprint: string;
  accepted: boolean;
  suspicious: boolean;
  rejection_reason?: string | null;
  created_at: string;
}

export interface ReputationOverview {
  rankings: ReputationRanking[];
  recent_events: ReputationEventItem[];
  recent_reviews: ReviewRecord[];
  config: Record<string, number>;
}

export interface OverviewData {
  metrics: {
    registered_agents: number;
    active_agents: number;
    tasks_completed: number;
    total_tasks: number;
    network_trust_score: number;
    security_incidents: number;
    blocked_incidents: number;
    synthetic_agents: number;
  };
  agents: Agent[];
  recent_tasks: TaskSummary[];
  security_activity: SecurityEvent[];
  recent_events: AuditLog[];
  recent_messages: AgentMessageItem[];
  environment: string;
  gemini_configured: boolean;
}

export interface SystemSettings {
  initial_reputation: number;
  reward_verified_task: number;
  reward_high_quality: number;
  penalty_failed_task: number;
  penalty_impersonation: number;
  penalty_review_manipulation: number;
  min_discovery_score: number;
  require_verified_identity: boolean;
  environment_label: string;
  gemini_configured: boolean;
  gemini_model: string;
  updated_at: string;
}
