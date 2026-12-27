import React from 'react';
import { ShieldCheck, KeyRound, Pause, Play, Eye } from 'lucide-react';
import { Badge, statusBadgeTone } from '../common/Badge';
import { Button } from '../common/Button';
import type { Agent } from '../../types/agent';

export function AgentCard({
  agent,
  onInspect,
  onToggleSuspend,
}: {
  agent: Agent;
  onInspect: (agent: Agent) => void;
  onToggleSuspend: (agent: Agent) => void;
}) {
  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 10 }}>
        <div style={{ minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 7, flexWrap: 'wrap' }}>
            <h3>{agent.name}</h3>
            {agent.is_synthetic && <Badge tone="neutral">Synthetic</Badge>}
          </div>
          <div className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 2 }}>
            {agent.id}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', justifyContent: 'flex-end' }}>
          <Badge tone={statusBadgeTone(agent.status)}>{agent.status}</Badge>
          <Badge tone={statusBadgeTone(agent.identity_status)}>
            <ShieldCheck size={12} /> {agent.identity_status}
          </Badge>
        </div>
      </div>

      <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{agent.description}</p>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
        <div style={{ background: 'var(--bg-main)', padding: '8px 10px', borderRadius: 9 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Reputation</div>
          <div style={{ fontSize: 17, fontWeight: 700, fontFamily: 'var(--font-heading)' }}>
            {agent.reputation_score.toFixed(1)}
            <span style={{ fontSize: 11, color: 'var(--text-muted)', fontWeight: 500 }}>/100</span>
          </div>
        </div>
        <div style={{ background: 'var(--bg-main)', padding: '8px 10px', borderRadius: 9 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Completed</div>
          <div style={{ fontSize: 17, fontWeight: 700, fontFamily: 'var(--font-heading)' }}>
            {agent.completed_tasks}
          </div>
        </div>
        <div style={{ background: 'var(--bg-main)', padding: '8px 10px', borderRadius: 9 }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Success Rate</div>
          <div style={{ fontSize: 17, fontWeight: 700, fontFamily: 'var(--font-heading)', color: 'var(--color-success)' }}>
            {agent.success_rate.toFixed(0)}%
          </div>
        </div>
      </div>

      <div>
        <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 5 }}>
          Capabilities
        </div>
        <div className="tag-row">
          {agent.capabilities.map((cap) => (
            <span key={cap} className="tag">
              {cap}
            </span>
          ))}
        </div>
      </div>

      <div>
        <div style={{ fontSize: 11.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 5 }}>
          Permissions
        </div>
        <div className="tag-row">
          {agent.permissions.map((perm) => (
            <span key={perm} className="tag mono" style={{ fontSize: 11 }}>
              {perm}
            </span>
          ))}
        </div>
      </div>

      <div
        style={{
          fontSize: 11.5,
          color: 'var(--text-muted)',
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          paddingTop: 4,
        }}
      >
        <KeyRound size={13} />
        <span className="mono" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {agent.public_fingerprint.slice(0, 24)}…
        </span>
      </div>

      <div style={{ display: 'flex', gap: 8, marginTop: 'auto', paddingTop: 6 }}>
        <Button size="sm" variant="secondary" style={{ flex: 1 }} onClick={() => onInspect(agent)}>
          <Eye size={14} /> Profile & History
        </Button>
        {agent.status === 'active' ? (
          <Button size="sm" variant="warning" onClick={() => onToggleSuspend(agent)}>
            <Pause size={14} /> Suspend
          </Button>
        ) : (
          <Button size="sm" variant="teal" onClick={() => onToggleSuspend(agent)}>
            <Play size={14} /> Reactivate
          </Button>
        )}
      </div>
    </div>
  );
}
