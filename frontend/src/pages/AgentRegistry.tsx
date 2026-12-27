import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Search, ShieldCheck } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { AgentCard } from '../components/agents/AgentCard';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { Modal, ConfirmDialog } from '../components/common/Modal';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { EmptyState } from '../components/common/EmptyState';
import { useToast } from '../components/common/Toast';
import { useAgents, useAgentHistory } from '../hooks/useAgents';
import { agentsApi } from '../services/agents';
import { formatDateTime, formatError } from '../services/api';
import type { Agent } from '../types/agent';

export function AgentRegistry() {
  const [params] = useSearchParams();
  const [search, setSearch] = useState(params.get('search') || '');
  const [includeSynthetic, setIncludeSynthetic] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [inspectAgent, setInspectAgent] = useState<Agent | null>(null);
  const [confirmToggle, setConfirmToggle] = useState<Agent | null>(null);

  const [form, setForm] = useState({
    id: '',
    name: '',
    role: 'Specialized Agent',
    owner: '',
    description: '',
    capabilities: '',
    permissions: 'read:release_spec, send:agent_message',
    responsibilities: '',
  });

  const toast = useToast();
  const qc = useQueryClient();
  const { data: agents, isLoading, error, refetch } = useAgents(includeSynthetic);
  const { data: history, isLoading: historyLoading } = useAgentHistory(inspectAgent?.id);

  const createMutation = useMutation({
    mutationFn: () =>
      agentsApi.create({
        id: form.id.trim() || undefined,
        name: form.name.trim(),
        role: form.role.trim(),
        owner: form.owner.trim(),
        description: form.description.trim(),
        capabilities: form.capabilities.split(',').map((s) => s.trim()).filter(Boolean),
        permissions: form.permissions.split(',').map((s) => s.trim()).filter(Boolean),
        responsibilities: form.responsibilities.split(',').map((s) => s.trim()).filter(Boolean),
        identity_status: 'verified',
      }),
    onSuccess: (created) => {
      toast.push('success', 'Agent registered', `${created.name} (${created.id}) issued cryptographic identity.`);
      setShowCreate(false);
      setForm({
        id: '',
        name: '',
        role: 'Specialized Agent',
        owner: '',
        description: '',
        capabilities: '',
        permissions: 'read:release_spec, send:agent_message',
        responsibilities: '',
      });
      qc.invalidateQueries({ queryKey: ['agents'] });
      qc.invalidateQueries({ queryKey: ['overview'] });
    },
    onError: (err) => toast.push('error', 'Registration failed', formatError(err)),
  });

  const toggleMutation = useMutation({
    mutationFn: (agent: Agent) =>
      agent.status === 'active'
        ? agentsApi.suspend(agent.id, 'Suspended by human operator from Agent Registry')
        : agentsApi.reactivate(agent.id, 'Reactivated by human operator from Agent Registry'),
    onSuccess: (updated) => {
      toast.push(
        updated.status === 'active' ? 'success' : 'warning',
        updated.status === 'active' ? 'Agent reactivated' : 'Agent suspended',
        `${updated.name} is now ${updated.status}.`
      );
      setConfirmToggle(null);
      qc.invalidateQueries({ queryKey: ['agents'] });
      qc.invalidateQueries({ queryKey: ['overview'] });
    },
    onError: (err) => toast.push('error', 'Action failed', formatError(err)),
  });

  const filtered = (agents || []).filter((a) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      a.id.toLowerCase().includes(q) ||
      a.name.toLowerCase().includes(q) ||
      a.owner.toLowerCase().includes(q) ||
      a.capabilities.some((c) => c.toLowerCase().includes(q))
    );
  });

  return (
    <PageContainer
      title="Agent Registry"
      subtitle="Manage registered autonomous agents, cryptographic identities, capabilities, and permissions."
      actions={
        <Button variant="primary" onClick={() => setShowCreate(true)}>
          <Plus size={15} /> Register Agent
        </Button>
      }
    >
      <div className="card card-compact" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <div className="header-search" style={{ maxWidth: 420 }}>
          <Search size={15} color="#8C98AC" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by ID, name, owner, or capability..."
          />
        </div>
        <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)', cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={includeSynthetic}
            onChange={(e) => setIncludeSynthetic(e.target.checked)}
          />
          Include synthetic red-team accounts
        </label>
      </div>

      {isLoading ? (
        <LoadingState rows={3} height={180} />
      ) : error ? (
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      ) : filtered.length === 0 ? (
        <div className="card">
          <EmptyState
            title="No matching agents"
            description="Adjust your search filter or register a new autonomous agent."
            action={
              <Button variant="primary" onClick={() => setShowCreate(true)}>
                <Plus size={15} /> Register Agent
              </Button>
            }
          />
        </div>
      ) : (
        <div className="grid-3">
          {filtered.map((agent) => (
            <AgentCard
              key={agent.id}
              agent={agent}
              onInspect={(a) => setInspectAgent(a)}
              onToggleSuspend={(a) => setConfirmToggle(a)}
            />
          ))}
        </div>
      )}

      {/* Register Agent Modal */}
      <Modal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        title="Register New Agent"
        subtitle="AgentMesh automatically issues an HMAC-SHA256 signing secret (kept server-side) and a SHA-256 public fingerprint."
        footer={
          <>
            <Button variant="secondary" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button
              variant="primary"
              disabled={!form.name.trim() || !form.owner.trim() || createMutation.isPending}
              onClick={() => createMutation.mutate()}
            >
              {createMutation.isPending ? 'Registering…' : 'Register Agent'}
            </Button>
          </>
        }
      >
        <div className="form-grid">
          <div className="field">
            <label>Agent Name *</label>
            <input
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g. Compliance Reviewer"
            />
          </div>
          <div className="field">
            <label>Agent ID (optional)</label>
            <input
              className="mono"
              value={form.id}
              onChange={(e) => setForm({ ...form, id: e.target.value })}
              placeholder="AGENT-CMP-004"
            />
          </div>
          <div className="field">
            <label>Role</label>
            <input
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
            />
          </div>
          <div className="field">
            <label>Owner / Team *</label>
            <input
              value={form.owner}
              onChange={(e) => setForm({ ...form, owner: e.target.value })}
              placeholder="e.g. Governance Team"
            />
          </div>
          <div className="field field-full">
            <label>Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe what this agent evaluates and reports."
            />
          </div>
          <div className="field field-full">
            <label>Capabilities (comma-separated)</label>
            <input
              value={form.capabilities}
              onChange={(e) => setForm({ ...form, capabilities: e.target.value })}
              placeholder="requirement analysis, documentation, scope validation"
            />
          </div>
          <div className="field field-full">
            <label>Permissions (comma-separated)</label>
            <input
              className="mono"
              value={form.permissions}
              onChange={(e) => setForm({ ...form, permissions: e.target.value })}
            />
          </div>
          <div className="field field-full">
            <label>Responsibilities (comma-separated)</label>
            <input
              value={form.responsibilities}
              onChange={(e) => setForm({ ...form, responsibilities: e.target.value })}
              placeholder="Verify compliance rules, Review documentation"
            />
          </div>
        </div>
      </Modal>

      {/* Profile & History Modal */}
      <Modal
        open={Boolean(inspectAgent)}
        onClose={() => setInspectAgent(null)}
        title={inspectAgent?.name || ''}
        subtitle={inspectAgent ? `${inspectAgent.id} · Owned by ${inspectAgent.owner}` : ''}
        large
        footer={
          <Button variant="secondary" onClick={() => setInspectAgent(null)}>
            Close
          </Button>
        }
      >
        {inspectAgent && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Badge tone={statusBadgeTone(inspectAgent.status)}>{inspectAgent.status}</Badge>
              <Badge tone={statusBadgeTone(inspectAgent.identity_status)}>
                <ShieldCheck size={12} /> {inspectAgent.identity_status}
              </Badge>
              <Badge tone="blue">Reputation {inspectAgent.reputation_score.toFixed(1)}/100</Badge>
              <Badge tone="neutral">Last active {formatDateTime(inspectAgent.last_active_at)}</Badge>
            </div>

            <div style={{ background: 'var(--bg-main)', padding: '10px 12px', borderRadius: 10 }}>
              <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginBottom: 3 }}>
                Public Identity Fingerprint (SHA-256 — secret never exposed via API)
              </div>
              <div className="mono" style={{ fontSize: 12, wordBreak: 'break-all' }}>
                {inspectAgent.public_fingerprint}
              </div>
            </div>

            {inspectAgent.responsibilities.length > 0 && (
              <div>
                <h3 style={{ marginBottom: 6 }}>Responsibilities</h3>
                <ul style={{ margin: 0, paddingLeft: 18, color: 'var(--text-secondary)', fontSize: 13 }}>
                  {inspectAgent.responsibilities.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <h3 style={{ marginBottom: 8 }}>Reputation History</h3>
              {historyLoading ? (
                <LoadingState rows={2} height={42} />
              ) : (history?.reputation_history.length || 0) === 0 ? (
                <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>No reputation events recorded.</div>
              ) : (
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Event</th>
                        <th>Previous</th>
                        <th>Delta</th>
                        <th>New</th>
                        <th>Reason</th>
                        <th>Time</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history!.reputation_history.map((e) => (
                        <tr key={e.id}>
                          <td className="mono" style={{ fontSize: 12 }}>{e.event_type}</td>
                          <td className="mono">{e.previous_score.toFixed(1)}</td>
                          <td
                            className="mono"
                            style={{
                              fontWeight: 700,
                              color: e.delta > 0 ? '#168A66' : e.delta < 0 ? '#B42334' : '#64718A',
                            }}
                          >
                            {e.delta > 0 ? `+${e.delta.toFixed(1)}` : e.delta.toFixed(1)}
                          </td>
                          <td className="mono" style={{ fontWeight: 600 }}>{e.new_score.toFixed(1)}</td>
                          <td style={{ fontSize: 12.5 }}>{e.reason}</td>
                          <td className="mono" style={{ fontSize: 11, whiteSpace: 'nowrap' }}>
                            {formatDateTime(e.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>

      {/* Confirm Suspend / Reactivate */}
      <ConfirmDialog
        open={Boolean(confirmToggle)}
        title={confirmToggle?.status === 'active' ? 'Suspend Agent?' : 'Reactivate Agent?'}
        message={
          confirmToggle?.status === 'active'
            ? `Suspending ${confirmToggle.name} (${confirmToggle.id}) immediately removes it from autonomous task discovery and blocks signed task messages until reactivated.`
            : `Reactivating ${confirmToggle?.name} (${confirmToggle?.id}) restores its eligibility for discovery and task execution.`
        }
        confirmLabel={confirmToggle?.status === 'active' ? 'Suspend Agent' : 'Reactivate Agent'}
        confirmVariant={confirmToggle?.status === 'active' ? 'warning' : 'primary'}
        loading={toggleMutation.isPending}
        onClose={() => setConfirmToggle(null)}
        onConfirm={() => confirmToggle && toggleMutation.mutate(confirmToggle)}
      />
    </PageContainer>
  );
}
