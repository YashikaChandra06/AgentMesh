import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bot,
  Activity,
  CheckSquare,
  Award,
  ShieldAlert,
  ArrowRight,
  Swords,
  Plus,
} from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { MetricCard } from '../components/dashboard/MetricCard';
import { NetworkGraph } from '../components/dashboard/NetworkGraph';
import { RecentTasks } from '../components/dashboard/RecentTasks';
import { SecurityActivity } from '../components/dashboard/SecurityActivity';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { useOverview } from '../hooks/useAuditLogs';
import { formatDateTime, formatError } from '../services/api';
import type { Agent } from '../types/agent';

export function Overview() {
  const { data, isLoading, error, refetch } = useOverview();
  const [selectedAgent, setSelectedAgent] = useState<Agent | null>(null);

  if (isLoading) {
    return (
      <PageContainer
        title="Network Overview"
        subtitle="Monitor your autonomous agent ecosystem, collaboration, and trust."
      >
        <LoadingState rows={5} height={82} />
      </PageContainer>
    );
  }

  if (error || !data) {
    return (
      <PageContainer
        title="Network Overview"
        subtitle="Monitor your autonomous agent ecosystem, collaboration, and trust."
      >
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      </PageContainer>
    );
  }

  const m = data.metrics;
  const activeRatio = m.registered_agents > 0 ? `${m.active_agents}/${m.registered_agents} online` : '0 online';

  return (
    <PageContainer
      title="Network Overview"
      subtitle="Monitor your autonomous agent ecosystem, collaboration, and trust."
      actions={
        <>
          <Link to="/simulator">
            <Button variant="secondary">
              <Swords size={15} /> Attack Simulator
            </Button>
          </Link>
          <Link to="/tasks">
            <Button variant="primary">
              <Plus size={15} /> New Assessment Task
            </Button>
          </Link>
        </>
      }
    >
      {/* Top 5 Metric Cards — real backend counts, no fabricated trends */}
      <div className="metrics-grid">
        <MetricCard
          icon={<Bot size={18} />}
          iconBg="#EEF2FF"
          iconColor="#4059E8"
          label="Registered Agents"
          value={m.registered_agents}
          note={m.synthetic_agents > 0 ? `+${m.synthetic_agents} synthetic test accounts` : 'Core verified identities'}
        />
        <MetricCard
          icon={<Activity size={18} />}
          iconBg="#E9F8F3"
          iconColor="#12A88A"
          label="Active Agents"
          value={m.active_agents}
          trend={activeRatio}
          note="Eligible for task discovery"
        />
        <MetricCard
          icon={<CheckSquare size={18} />}
          iconBg="#E9F8F3"
          iconColor="#168A66"
          label="Tasks Completed"
          value={m.tasks_completed}
          trend={m.total_tasks > 0 ? `of ${m.total_tasks} total` : undefined}
          note="Verified release assessments"
        />
        <MetricCard
          icon={<Award size={18} />}
          iconBg="#EEF2FF"
          iconColor="#4059E8"
          label="Network Trust Score"
          value={`${m.network_trust_score.toFixed(1)}`}
          note="Mean score across core agents (/100)"
        />
        <MetricCard
          icon={<ShieldAlert size={18} />}
          iconBg={m.security_incidents > 0 ? '#FFF0F1' : '#E9F8F3'}
          iconColor={m.security_incidents > 0 ? '#DC5362' : '#12A88A'}
          label="Security Incidents"
          value={m.security_incidents}
          trend={m.security_incidents > 0 ? `${m.blocked_incidents} blocked` : 'Clean'}
          note="Detected attack attempts"
        />
      </div>

      {/* Network Topology + Selected Node Details */}
      <div className="grid-asym">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Agent Network Visualization</div>
              <div className="card-subtitle">
                Interactive live topology — click any node to inspect identity, reputation, and status.
              </div>
            </div>
            <Link to="/network" className="btn btn-sm btn-secondary">
              Full Graph <ArrowRight size={13} />
            </Link>
          </div>
          <NetworkGraph
            agents={data.agents}
            messages={data.recent_messages}
            selectedId={selectedAgent?.id}
            onSelectAgent={setSelectedAgent}
            height={360}
          />
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, marginTop: 12, fontSize: 12, color: 'var(--text-secondary)' }}>
            <span><strong style={{ color: '#12A88A' }}>●</strong> Verified</span>
            <span><strong style={{ color: '#E9A23B' }}>●</strong> Pending</span>
            <span><strong style={{ color: '#8C98AC' }}>●</strong> Suspended</span>
            <span><strong style={{ color: '#DC5362' }}>●</strong> Malicious / Blocked</span>
            <span><strong style={{ color: '#4059E8' }}>●</strong> Network Coordinator</span>
          </div>
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="card-header" style={{ marginBottom: 4 }}>
            <div>
              <div className="card-title">
                {selectedAgent ? selectedAgent.name : 'Selected Node Inspector'}
              </div>
              <div className="card-subtitle">
                {selectedAgent ? selectedAgent.id : 'ORCHESTRATOR-CORE (Hub)'}
              </div>
            </div>
            {selectedAgent ? (
              <Badge tone={statusBadgeTone(selectedAgent.status)}>{selectedAgent.status}</Badge>
            ) : (
              <Badge tone="blue">Coordinator</Badge>
            )}
          </div>

          {selectedAgent ? (
            <>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{selectedAgent.description}</p>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <div style={{ background: 'var(--bg-main)', padding: '9px 11px', borderRadius: 9 }}>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Reputation</div>
                  <div style={{ fontSize: 18, fontWeight: 700 }}>{selectedAgent.reputation_score.toFixed(1)}/100</div>
                </div>
                <div style={{ background: 'var(--bg-main)', padding: '9px 11px', borderRadius: 9 }}>
                  <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Identity</div>
                  <div style={{ fontSize: 14, fontWeight: 600, marginTop: 3 }}>
                    <Badge tone={statusBadgeTone(selectedAgent.identity_status)}>
                      {selectedAgent.identity_status}
                    </Badge>
                  </div>
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 5 }}>
                  Capabilities
                </div>
                <div className="tag-row">
                  {selectedAgent.capabilities.map((c) => (
                    <span key={c} className="tag">{c}</span>
                  ))}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 4 }}>
                  Public Fingerprint (SHA-256)
                </div>
                <div className="mono" style={{ fontSize: 11, color: 'var(--text-secondary)', wordBreak: 'break-all' }}>
                  {selectedAgent.public_fingerprint}
                </div>
              </div>
              <Link to={`/registry?search=${encodeURIComponent(selectedAgent.id)}`} className="btn btn-sm btn-secondary">
                Open Full Agent Profile
              </Link>
            </>
          ) : (
            <>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                Coordinates capability-based discovery, HMAC-SHA256 signature verification, independent
                output validation, and reputation enforcement across all registered agents.
              </p>
              <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-main)', marginTop: 4 }}>
                Recent Signed Messages
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 210, overflowY: 'auto' }}>
                {data.recent_messages.slice(0, 4).map((msg) => (
                  <div
                    key={msg.id}
                    style={{
                      padding: '8px 10px',
                      borderRadius: 9,
                      border: '1px solid var(--border-color)',
                      background: msg.verification_status === 'rejected' ? '#FFF0F1' : '#FAFBFD',
                      fontSize: 12,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6 }}>
                      <span className="mono" style={{ fontWeight: 600, fontSize: 11 }}>
                        {msg.sender_id} → {msg.recipient_id}
                      </span>
                      <Badge tone={statusBadgeTone(msg.verification_status)}>{msg.verification_status}</Badge>
                    </div>
                    <div style={{ color: 'var(--text-secondary)', marginTop: 3, fontSize: 12 }}>
                      {msg.content.slice(0, 96)}{msg.content.length > 96 ? '…' : ''}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Recent Tasks */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Recent Tasks</div>
            <div className="card-subtitle">Live collaborative assessments executed by the agent network.</div>
          </div>
          <Link to="/tasks" className="btn btn-sm btn-secondary">
            Manage Tasks <ArrowRight size={13} />
          </Link>
        </div>
        <RecentTasks tasks={data.recent_tasks} />
      </div>

      {/* Security Activity & Recent Network Events */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Security Activity</div>
              <div className="card-subtitle">Detected attacks, defense outcomes, and reputation penalties.</div>
            </div>
            <Link to="/security" className="btn btn-sm btn-secondary">
              Security Center
            </Link>
          </div>
          <SecurityActivity events={data.security_activity} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Recent Network Events</div>
              <div className="card-subtitle">Real persistent events recorded in the backend audit log.</div>
            </div>
            <Link to="/audit" className="btn btn-sm btn-secondary">
              Full Audit Trail
            </Link>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
            {data.recent_events.slice(0, 7).map((ev) => (
              <div
                key={ev.id}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  justifyContent: 'space-between',
                  gap: 10,
                  paddingBottom: 9,
                  borderBottom: '1px solid var(--border-color)',
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontSize: 13, color: 'var(--text-main)' }}>{ev.description}</div>
                  <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
                    {ev.actor} · {ev.event_type} · {formatDateTime(ev.timestamp)}
                  </div>
                </div>
                <Badge tone={statusBadgeTone(ev.outcome)}>{ev.outcome}</Badge>
              </div>
            ))}
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
