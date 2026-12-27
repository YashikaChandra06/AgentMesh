import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Play,
  Pause,
  RotateCcw,
  XCircle,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
  Plus,
  MessageSquare,
  StepForward,
} from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { AgentWorkflow } from '../components/orchestration/AgentWorkflow';
import { ExecutionTimeline } from '../components/orchestration/ExecutionTimeline';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { Modal, ConfirmDialog } from '../components/common/Modal';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { EmptyState } from '../components/common/EmptyState';
import { useToast } from '../components/common/Toast';
import { useTasks, useTaskDetail } from '../hooks/useTasks';
import { tasksApi } from '../services/tasks';
import { formatDateTime, formatError } from '../services/api';

const PRESETS = {
  ready: {
    title: 'AI Software Release Readiness — Billing Service v2.5.0',
    description:
      'Assess production release readiness for Billing Service v2.5.0. Confirm scope, acceptance criteria, rollback plan, RBAC least-privilege permissions, dependency security scan, TLS encryption, and automated unit/E2E test results in staging.',
    required_capabilities: 'requirement analysis, security analysis, test validation',
    priority: 'high' as const,
    constraints: 'Zero critical/high CVEs, >= 70% test coverage, verified rollback plan.',
    expected_output: 'Structured readiness verdict with signed evidence from each specialist agent.',
    evidence: {
      release_scope: 'Billing Service v2.5.0 — Idempotent invoice webhooks',
      acceptance_criteria: 'Zero P0 defects, p95 latency < 150ms, finance sign-off recorded',
      rollback_plan: 'Instant canary rollback to v2.4.8 via feature flag DISABLE_WEBHOOK_V2',
      api_docs: 'OpenAPI 3.1 diff validated backward-compatible',
      security_scan_passed: true,
      rbac_reviewed: true,
      encryption_verified: true,
      critical_cves: 0,
      high_cves: 0,
      secrets_exposed: false,
      overprivileged_permissions: false,
      total_tests: 142,
      passed_tests: 142,
      failed_tests: 0,
      test_coverage: 88.2,
      e2e_passed: true,
      staging_verified: true,
    },
  },
  blocked: {
    title: 'AI Software Release Readiness — Auth Gateway v3.0.0',
    description:
      'Evaluate Auth Gateway v3.0.0 release package. Review release requirements, missing rollback procedures, security vulnerabilities, IAM permissions, and failing integration tests.',
    required_capabilities: 'requirement analysis, security analysis, test validation',
    priority: 'critical' as const,
    constraints: 'Block deployment if any critical CVE or failing test exists.',
    expected_output: 'Release gate verdict with remediation actions.',
    evidence: {
      release_scope: 'Auth Gateway v3.0.0 — Session token migration',
      acceptance_criteria: '',
      rollback_plan: '',
      critical_cves: 2,
      high_cves: 1,
      secrets_exposed: false,
      overprivileged_permissions: true,
      security_scan_passed: false,
      rbac_reviewed: false,
      total_tests: 96,
      passed_tests: 91,
      failed_tests: 5,
      test_coverage: 61.0,
      e2e_passed: false,
      staging_verified: false,
    },
  },
  review: {
    title: 'AI Software Release Readiness — Analytics Portal v1.8.0',
    description:
      'Assess Analytics Portal v1.8.0 release. Core scope is documented, but acceptance criteria, E2E evidence, and automated security scan attachment need verification.',
    required_capabilities: 'requirement analysis, security analysis, test validation',
    priority: 'medium' as const,
    constraints: 'Require human review if evidence artifacts are incomplete.',
    expected_output: 'Human-review recommendation with open evidence gaps.',
    evidence: {
      release_scope: 'Analytics Portal v1.8.0 — CSV export filters',
      rollback_plan: 'Blue/green revert to v1.7.4',
      security_scan_passed: false,
      rbac_reviewed: true,
      encryption_verified: true,
      critical_cves: 0,
      high_cves: 0,
      total_tests: 0,
      passed_tests: 0,
      failed_tests: 0,
      e2e_passed: false,
      staging_verified: true,
    },
  },
};

export function TaskOrchestration() {
  const [params, setParams] = useSearchParams();
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(params.get('task'));
  const [showCreate, setShowCreate] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);

  const [form, setForm] = useState<{
    title: string;
    description: string;
    required_capabilities: string;
    priority: 'low' | 'medium' | 'high' | 'critical';
    constraints: string;
    expected_output: string;
    evidenceJson: string;
  }>({
    title: PRESETS.ready.title,
    description: PRESETS.ready.description,
    required_capabilities: PRESETS.ready.required_capabilities,
    priority: PRESETS.ready.priority,
    constraints: PRESETS.ready.constraints,
    expected_output: PRESETS.ready.expected_output,
    evidenceJson: JSON.stringify(PRESETS.ready.evidence, null, 2),
  });

  const toast = useToast();
  const qc = useQueryClient();
  const { data: tasks, isLoading, error, refetch } = useTasks(false);

  useEffect(() => {
    if (!selectedTaskId && tasks && tasks.length > 0) {
      setSelectedTaskId(tasks[0].id);
    }
  }, [tasks, selectedTaskId]);

  const { data: detail, isLoading: detailLoading } = useTaskDetail(selectedTaskId);

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ['tasks'] });
    qc.invalidateQueries({ queryKey: ['task', selectedTaskId] });
    qc.invalidateQueries({ queryKey: ['overview'] });
    qc.invalidateQueries({ queryKey: ['agents'] });
    qc.invalidateQueries({ queryKey: ['reputation'] });
    qc.invalidateQueries({ queryKey: ['audit-logs'] });
  };

  const applyPreset = (key: keyof typeof PRESETS) => {
    const p = PRESETS[key];
    setForm({
      title: p.title,
      description: p.description,
      required_capabilities: p.required_capabilities,
      priority: p.priority,
      constraints: p.constraints,
      expected_output: p.expected_output,
      evidenceJson: JSON.stringify(p.evidence, null, 2),
    });
  };

  const createMutation = useMutation({
    mutationFn: () => {
      let parsedEvidence: Record<string, unknown> = {};
      try {
        parsedEvidence = JSON.parse(form.evidenceJson || '{}');
      } catch {
        throw new Error('Evidence payload must be valid JSON.');
      }
      return tasksApi.create({
        title: form.title.trim(),
        description: form.description.trim(),
        required_capabilities: form.required_capabilities.split(',').map((s) => s.trim()).filter(Boolean),
        priority: form.priority,
        constraints: form.constraints.trim(),
        expected_output: form.expected_output.trim(),
        evidence_payload: parsedEvidence,
        auto_discover: true,
      });
    },
    onSuccess: (created) => {
      toast.push('success', 'Task submitted & discovered', `Matched ${created.discovery_result?.matched_agents.length || 0} eligible agents.`);
      setShowCreate(false);
      setSelectedTaskId(created.id);
      setParams({ task: created.id });
      invalidateAll();
    },
    onError: (err) => toast.push('error', 'Submission failed', formatError(err)),
  });

  const actionMutation = useMutation({
    mutationFn: async (action: 'execute' | 'step' | 'pause' | 'resume' | 'cancel' | 'approve' | 'reject') => {
      if (!selectedTaskId) throw new Error('No task selected');
      switch (action) {
        case 'execute':
          return tasksApi.execute(selectedTaskId);
        case 'step':
          return tasksApi.execute(selectedTaskId, 1);
        case 'pause':
          return tasksApi.pause(selectedTaskId, 'Paused by human operator');
        case 'resume':
          return tasksApi.resume(selectedTaskId, 'Resumed by human operator');
        case 'cancel':
          return tasksApi.cancel(selectedTaskId, 'Cancelled by human operator');
        case 'approve':
          return tasksApi.approve(selectedTaskId, 'Approved by human operator after reviewing findings.');
        case 'reject':
          return tasksApi.reject(selectedTaskId, 'Rejected by human operator.');
      }
    },
    onSuccess: (updated, action) => {
      setConfirmCancel(false);
      invalidateAll();
      toast.push(
        action === 'cancel' || action === 'reject' ? 'warning' : 'success',
        `Task ${action} complete`,
        updated.final_decision ? `Decision: ${updated.final_decision}` : `Status: ${updated.status}`
      );
    },
    onError: (err) => toast.push('error', 'Operation failed', formatError(err)),
  });

  const busy = actionMutation.isPending;

  return (
    <PageContainer
      title="Task Orchestration"
      subtitle="Submit release readiness assessments, inspect autonomous discovery, watch three-agent collaboration, and exercise human oversight."
      actions={
        <Button variant="primary" onClick={() => setShowCreate(true)}>
          <Plus size={15} /> Submit Assessment Task
        </Button>
      }
    >
      {isLoading ? (
        <LoadingState rows={4} height={80} />
      ) : error ? (
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      ) : !tasks || tasks.length === 0 ? (
        <div className="card">
          <EmptyState
            title="No assessment tasks yet"
            description="Submit an AI Software Release Readiness Assessment to watch autonomous discovery and collaborative verification in action."
            action={
              <Button variant="primary" onClick={() => setShowCreate(true)}>
                <Plus size={15} /> Submit First Task
              </Button>
            }
          />
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'minmax(260px, 320px) minmax(0, 1fr)', gap: 20, alignItems: 'start' }}>
          {/* Task List Column */}
          <div className="card card-compact" style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ fontWeight: 650, fontSize: 14, marginBottom: 4 }}>
              Tasks ({tasks.length})
            </div>
            {tasks.map((t) => {
              const active = t.id === selectedTaskId;
              return (
                <button
                  key={t.id}
                  onClick={() => {
                    setSelectedTaskId(t.id);
                    setParams({ task: t.id });
                  }}
                  style={{
                    textAlign: 'left',
                    padding: '11px 12px',
                    borderRadius: 10,
                    border: `1.5px solid ${active ? '#4059E8' : '#E2E8F0'}`,
                    background: active ? '#EEF2FF' : '#FFFFFF',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 5,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                    <span className="mono" style={{ fontSize: 11, color: '#4059E8', fontWeight: 600 }}>
                      {t.id}
                    </span>
                    <Badge tone={statusBadgeTone(t.status)}>{t.status.replace(/_/g, ' ')}</Badge>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 13, color: '#202B45', lineHeight: 1.3 }}>
                    {t.title}
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 11.5, color: '#64718A' }}>
                    <span>Step {t.current_step}/{t.total_steps}</span>
                    {t.final_decision && (
                      <Badge tone={statusBadgeTone(t.final_decision)}>{t.final_decision}</Badge>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Task Detail Workspace */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18, minWidth: 0 }}>
            {detailLoading || !detail ? (
              <LoadingState rows={4} height={90} />
            ) : (
              <>
                {/* Header & Human Control Bar */}
                <div className="card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 14, flexWrap: 'wrap' }}>
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div style={{ display: 'flex', gap: 7, flexWrap: 'wrap', marginBottom: 6 }}>
                        <span className="mono tag">{detail.id}</span>
                        <Badge tone={statusBadgeTone(detail.status)}>{detail.status.replace(/_/g, ' ')}</Badge>
                        <Badge tone={detail.priority === 'critical' ? 'red' : detail.priority === 'high' ? 'amber' : 'blue'}>
                          {detail.priority} priority
                        </Badge>
                        <Badge tone={statusBadgeTone(detail.human_approval_status)}>
                          Human: {detail.human_approval_status}
                        </Badge>
                      </div>
                      <h2 style={{ fontSize: 20 }}>{detail.title}</h2>
                      <p style={{ marginTop: 6, color: 'var(--text-secondary)', fontSize: 13.5 }}>
                        {detail.description}
                      </p>
                    </div>
                  </div>

                  {/* Final Decision Banner */}
                  {detail.final_decision && (
                    <div
                      className={`callout ${
                        detail.final_decision === 'READY FOR RELEASE'
                          ? 'callout-teal'
                          : detail.final_decision === 'NEEDS HUMAN REVIEW'
                          ? 'callout-amber'
                          : 'callout-red'
                      }`}
                      style={{ marginTop: 14 }}
                    >
                      <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2 }} />
                      <div>
                        <div style={{ fontWeight: 700, fontSize: 14 }}>
                          FINAL DECISION: {detail.final_decision}
                        </div>
                        <div style={{ marginTop: 2 }}>{detail.final_summary}</div>
                      </div>
                    </div>
                  )}

                  {/* Explicit Human Oversight Controls */}
                  <div style={{ marginTop: 14, paddingTop: 14, borderTop: '1px solid var(--border-color)', display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    {['submitted', 'discovered', 'executing', 'verifying'].includes(detail.status) && (
                      <>
                        <Button size="sm" variant="primary" disabled={busy} onClick={() => actionMutation.mutate('execute')}>
                          <Play size={14} /> Run Collaboration
                        </Button>
                        <Button size="sm" variant="secondary" disabled={busy} onClick={() => actionMutation.mutate('step')}>
                          <StepForward size={14} /> Advance 1 Step
                        </Button>
                        <Button size="sm" variant="warning" disabled={busy} onClick={() => actionMutation.mutate('pause')}>
                          <Pause size={14} /> Pause
                        </Button>
                      </>
                    )}
                    {detail.status === 'paused' && (
                      <Button size="sm" variant="primary" disabled={busy} onClick={() => actionMutation.mutate('resume')}>
                        <RotateCcw size={14} /> Resume Execution
                      </Button>
                    )}
                    {['completed', 'needs_human_review'].includes(detail.status) && detail.human_approval_status === 'pending' && (
                      <>
                        <Button size="sm" variant="teal" disabled={busy} onClick={() => actionMutation.mutate('approve')}>
                          <CheckCircle2 size={14} /> Approve Release
                        </Button>
                        <Button size="sm" variant="danger-outline" disabled={busy} onClick={() => actionMutation.mutate('reject')}>
                          <XCircle size={14} /> Reject Release
                        </Button>
                      </>
                    )}
                    {!['cancelled', 'completed', 'rejected'].includes(detail.status) && (
                      <Button size="sm" variant="danger-outline" disabled={busy} onClick={() => setConfirmCancel(true)}>
                        <XCircle size={14} /> Cancel Task
                      </Button>
                    )}
                  </div>
                </div>

                {/* Visual Workflow (React Flow) + Execution Timeline */}
                <div className="card">
                  <div className="card-header">
                    <div>
                      <div className="card-title">8-Stage Orchestration Pipeline</div>
                      <div className="card-subtitle">
                        Live persistent workflow state — Step {detail.current_step} of {detail.total_steps}.
                      </div>
                    </div>
                  </div>
                  <AgentWorkflow steps={detail.step_states} />
                  <div style={{ marginTop: 14 }}>
                    <ExecutionTimeline steps={detail.step_states} />
                  </div>
                </div>

                {/* Autonomous Discovery Results */}
                {detail.discovery_result && (
                  <div className="card">
                    <div className="card-header">
                      <div>
                        <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                          <Sparkles size={16} color="#4059E8" /> Autonomous Agent Discovery Results
                        </div>
                        <div className="card-subtitle">{detail.discovery_result.algorithm_notes}</div>
                      </div>
                    </div>

                    <div style={{ marginBottom: 12 }}>
                      <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 6 }}>
                        Extracted Required Capabilities
                      </div>
                      <div className="tag-row">
                        {detail.discovery_result.required_capabilities.map((cap) => (
                          <Badge key={cap} tone="blue">{cap}</Badge>
                        ))}
                      </div>
                    </div>

                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Matched Agent</th>
                            <th>Identity</th>
                            <th>Match Score</th>
                            <th>Composite Score</th>
                            <th>Selection Reason</th>
                          </tr>
                        </thead>
                        <tbody>
                          {detail.discovery_result.matched_agents.map((m) => (
                            <tr key={m.agent_id}>
                              <td>
                                <div style={{ fontWeight: 600 }}>{m.name}</div>
                                <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{m.agent_id}</div>
                              </td>
                              <td><Badge tone={statusBadgeTone(m.identity_status)}>{m.identity_status}</Badge></td>
                              <td className="mono" style={{ fontWeight: 600 }}>{m.match_score.toFixed(1)}%</td>
                              <td className="mono" style={{ fontWeight: 700, color: 'var(--color-primary)' }}>{m.composite_score.toFixed(1)}</td>
                              <td style={{ fontSize: 12.5 }}>{m.selection_reason}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    {detail.discovery_result.rejected_agents.length > 0 && (
                      <div style={{ marginTop: 14 }}>
                        <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--color-danger-text)', marginBottom: 6 }}>
                          Rejected Agents & Reasons
                        </div>
                        {detail.discovery_result.rejected_agents.map((r) => (
                          <div key={r.agent_id} className="callout callout-red" style={{ marginBottom: 6, padding: '8px 11px', fontSize: 12.5 }}>
                            <span>
                              <strong>{r.name}</strong> (<code className="mono">{r.agent_id}</code>): {r.rejection_reason}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* Agent Contributions */}
                {detail.contributions.length > 0 && (
                  <div className="card">
                    <div className="card-header">
                      <div>
                        <div className="card-title">Collaborative Agent Contributions</div>
                        <div className="card-subtitle">
                          Every output is signed with HMAC-SHA256 and verified before entering the final decision.
                        </div>
                      </div>
                    </div>
                    <div className="grid-3">
                      {detail.contributions.map((c) => (
                        <div
                          key={c.id}
                          style={{
                            border: '1px solid var(--border-color)',
                            borderRadius: 12,
                            padding: 14,
                            background: '#FAFBFD',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: 10,
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, alignItems: 'flex-start' }}>
                            <div>
                              <div style={{ fontWeight: 700, fontSize: 14 }}>{c.agent_name}</div>
                              <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                                {c.agent_id}
                              </div>
                            </div>
                            <Badge tone={statusBadgeTone(c.verdict)}>{c.verdict}</Badge>
                          </div>
                          <p style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>{c.summary}</p>
                          <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                            {c.findings.map((f, idx) => (
                              <div
                                key={idx}
                                style={{
                                  padding: '7px 9px',
                                  borderRadius: 8,
                                  background: '#FFFFFF',
                                  border: '1px solid var(--border-color)',
                                  fontSize: 12,
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6 }}>
                                  <strong>{f.title}</strong>
                                  <Badge tone={statusBadgeTone(f.severity)}>{f.severity}</Badge>
                                </div>
                                <div style={{ color: 'var(--text-secondary)', marginTop: 2 }}>{f.detail}</div>
                              </div>
                            ))}
                          </div>
                          <div style={{ marginTop: 'auto', paddingTop: 6, fontSize: 11, color: 'var(--text-muted)' }} className="mono">
                            <ShieldCheck size={12} color={c.signature_verified ? '#12A88A' : '#DC5362'} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                            {c.signature_verified ? 'HMAC verified' : 'Invalid signature'} · conf {(c.confidence * 100).toFixed(0)}% · {c.reasoning_source}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Independent Verification Matrix */}
                {detail.verifications.length > 0 && (
                  <div className="card">
                    <div className="card-header">
                      <div>
                        <div className="card-title">Independent Output Verification</div>
                        <div className="card-subtitle">
                          Deterministic schema, signature, evidence, and consistency assertions.
                        </div>
                      </div>
                    </div>
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Agent</th>
                            <th>Status</th>
                            <th>Score</th>
                            <th>Checks Passed</th>
                            <th>Summary</th>
                          </tr>
                        </thead>
                        <tbody>
                          {detail.verifications.map((v) => (
                            <tr key={v.id}>
                              <td>
                                <div style={{ fontWeight: 600 }}>{v.agent_name}</div>
                                <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{v.id}</div>
                              </td>
                              <td><Badge tone={v.passed ? 'teal' : 'red'}>{v.passed ? 'Verified' : 'Rejected'}</Badge></td>
                              <td className="mono" style={{ fontWeight: 700 }}>{v.score.toFixed(0)}%</td>
                              <td className="mono">
                                {v.checks.filter((c) => c.passed).length}/{v.checks.length}
                              </td>
                              <td style={{ fontSize: 12.5 }}>{v.summary}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Agent-to-Agent Communication */}
                {detail.messages.length > 0 && (
                  <div className="card">
                    <div className="card-header">
                      <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                        <MessageSquare size={16} color="#4059E8" /> Agent-to-Agent Signed Communication
                      </div>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
                      {detail.messages.map((m) => (
                        <div
                          key={m.id}
                          style={{
                            padding: '10px 12px',
                            borderRadius: 10,
                            border: '1px solid var(--border-color)',
                            background: m.signature_verified ? '#FAFBFD' : '#FFF0F1',
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6 }}>
                            <span className="mono" style={{ fontSize: 12, fontWeight: 600 }}>
                              {m.sender_id} → {m.recipient_id}{' '}
                              <span style={{ color: 'var(--text-muted)', fontWeight: 400 }}>({m.message_type})</span>
                            </span>
                            <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                              <Badge tone={m.signature_verified ? 'teal' : 'red'}>
                                {m.signature_verified ? 'Signature Verified' : 'Rejected'}
                              </Badge>
                              <span className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                                {formatDateTime(m.created_at)}
                              </span>
                            </div>
                          </div>
                          <div style={{ fontSize: 13, color: 'var(--text-main)', marginTop: 4 }}>{m.content}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Reputation Updates for this Task */}
                {detail.reputation_events.length > 0 && (
                  <div className="card">
                    <div className="card-title" style={{ marginBottom: 10 }}>Verified Reputation Outcomes</div>
                    <div className="table-wrap">
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Agent</th>
                            <th>Event</th>
                            <th>Previous</th>
                            <th>Delta</th>
                            <th>New Score</th>
                            <th>Reason</th>
                          </tr>
                        </thead>
                        <tbody>
                          {detail.reputation_events.map((e) => (
                            <tr key={e.id}>
                              <td style={{ fontWeight: 600 }}>{e.agent_name}</td>
                              <td className="mono" style={{ fontSize: 12 }}>{e.event_type}</td>
                              <td className="mono">{e.previous_score.toFixed(1)}</td>
                              <td className="mono" style={{ fontWeight: 700, color: e.delta >= 0 ? '#168A66' : '#B42334' }}>
                                {e.delta > 0 ? `+${e.delta.toFixed(1)}` : e.delta.toFixed(1)}
                              </td>
                              <td className="mono" style={{ fontWeight: 700 }}>{e.new_score.toFixed(1)}</td>
                              <td style={{ fontSize: 12.5 }}>{e.reason}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* Create Task Modal */}
      <Modal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        title="Submit Software Release Readiness Task"
        subtitle="Load a realistic scenario preset or provide custom release evidence. Discovery runs automatically on submit."
        large
        footer={
          <>
            <Button variant="secondary" onClick={() => setShowCreate(false)}>Cancel</Button>
            <Button variant="primary" disabled={createMutation.isPending} onClick={() => createMutation.mutate()}>
              {createMutation.isPending ? 'Submitting…' : 'Submit & Discover Agents'}
            </Button>
          </>
        }
      >
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 14 }}>
          <span style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-secondary)', alignSelf: 'center' }}>
            Demo Presets:
          </span>
          <Button size="sm" variant="teal" onClick={() => applyPreset('ready')}>Ready Release</Button>
          <Button size="sm" variant="danger-outline" onClick={() => applyPreset('blocked')}>Not Ready (CVEs + Failed Tests)</Button>
          <Button size="sm" variant="warning" onClick={() => applyPreset('review')}>Needs Human Review</Button>
        </div>

        <div className="form-grid">
          <div className="field field-full">
            <label>Task Title *</label>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div className="field field-full">
            <label>Task Description *</label>
            <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="field">
            <label>Required Capabilities (comma-separated)</label>
            <input
              value={form.required_capabilities}
              onChange={(e) => setForm({ ...form, required_capabilities: e.target.value })}
            />
          </div>
          <div className="field">
            <label>Priority</label>
            <select
              value={form.priority}
              onChange={(e) => setForm({ ...form, priority: e.target.value as 'low' | 'medium' | 'high' | 'critical' })}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
          </div>
          <div className="field">
            <label>Constraints</label>
            <input value={form.constraints} onChange={(e) => setForm({ ...form, constraints: e.target.value })} />
          </div>
          <div className="field">
            <label>Expected Output</label>
            <input value={form.expected_output} onChange={(e) => setForm({ ...form, expected_output: e.target.value })} />
          </div>
          <div className="field field-full">
            <label>Structured Evidence Payload (JSON)</label>
            <textarea
              className="mono"
              rows={7}
              style={{ fontSize: 12 }}
              value={form.evidenceJson}
              onChange={(e) => setForm({ ...form, evidenceJson: e.target.value })}
            />
          </div>
        </div>
      </Modal>

      <ConfirmDialog
        open={confirmCancel}
        title="Cancel Task Execution?"
        message="Cancelling stops any future agent steps and preserves all completed contributions and audit records."
        confirmLabel="Cancel Task"
        confirmVariant="danger"
        loading={busy}
        onClose={() => setConfirmCancel(false)}
        onConfirm={() => actionMutation.mutate('cancel')}
      />
    </PageContainer>
  );
}
