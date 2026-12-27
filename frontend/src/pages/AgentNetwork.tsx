import React, { useState } from 'react';
import { ShieldCheck, KeyRound, MessageSquare } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { NetworkGraph } from '../components/dashboard/NetworkGraph';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { useOverview } from '../hooks/useAuditLogs';
import { formatDateTime, formatError } from '../services/api';
import type { Agent } from '../types/agent';

export function AgentNetwork() {
  const { data, isLoading, error, refetch } = useOverview();
  const [selected, setSelected] = useState<Agent | null>(null);
  const [showSynthetic, setShowSynthetic] = useState(true);

  if (isLoading) {
    return (
      <PageContainer title="Agent Network" subtitle="Live identity graph and verified peer-to-peer message links.">
        <LoadingState rows={3} height={140} />
      </PageContainer>
    );
  }
  if (error || !data) {
    return (
      <PageContainer title="Agent Network" subtitle="Live identity graph and verified peer-to-peer message links.">
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      </PageContainer>
    );
  }

  const visibleAgents = showSynthetic ? data.agents : data.agents.filter((a) => !a.is_synthetic);

  return (
    <PageContainer
      title="Agent Network"
      subtitle="Explore autonomous agent relationships, identity trust tiers, and signed communication channels."
      actions={
        <Button variant={showSynthetic ? 'primary' : 'secondary'} onClick={() => setShowSynthetic((v) => !v)}>
          {showSynthetic ? 'Showing Synthetic Red-Team Nodes' : 'Show Synthetic Nodes'}
        </Button>
      }
    >
      <div className="grid-asym">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Mesh Topology</div>
              <div className="card-subtitle">
                Drag nodes to inspect edges. Dashed red edges denote blocked or isolated synthetic test accounts.
              </div>
            </div>
            <Badge tone="blue">{visibleAgents.length} nodes</Badge>
          </div>
          <NetworkGraph
            agents={visibleAgents}
            messages={data.recent_messages}
            selectedId={selected?.id}
            onSelectAgent={setSelected}
            height={500}
          />
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="card">
            <div className="card-title" style={{ marginBottom: 10 }}>
              {selected ? selected.name : 'Select an Agent Node'}
            </div>
            {selected ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, fontSize: 13 }}>
                <div className="mono" style={{ color: 'var(--text-secondary)' }}>{selected.id}</div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  <Badge tone={statusBadgeTone(selected.status)}>{selected.status}</Badge>
                  <Badge tone={statusBadgeTone(selected.identity_status)}>
                    <ShieldCheck size={12} /> {selected.identity_status}
                  </Badge>
                  {selected.is_synthetic && <Badge tone="neutral">synthetic</Badge>}
                </div>
                <p style={{ color: 'var(--text-secondary)' }}>{selected.description}</p>
                <div>
                  <strong>Owner:</strong> {selected.owner}
                </div>
                <div>
                  <strong>Reputation:</strong>{' '}
                  <span className="mono" style={{ fontWeight: 700 }}>{selected.reputation_score.toFixed(1)}/100</span>
                </div>
                <div>
                  <strong style={{ display: 'block', marginBottom: 5 }}>Capabilities</strong>
                  <div className="tag-row">
                    {selected.capabilities.map((c) => (
                      <span key={c} className="tag">{c}</span>
                    ))}
                  </div>
                </div>
                <div>
                  <strong style={{ display: 'block', marginBottom: 5 }}>Permissions</strong>
                  <div className="tag-row">
                    {selected.permissions.map((p) => (
                      <span key={p} className="tag mono" style={{ fontSize: 11 }}>{p}</span>
                    ))}
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11.5, color: 'var(--text-muted)' }}>
                  <KeyRound size={13} />
                  <span className="mono" style={{ wordBreak: 'break-all' }}>{selected.public_fingerprint}</span>
                </div>
              </div>
            ) : (
              <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                Click any agent node inside the graph to inspect its verifiable identity, capabilities, permissions, and reputation standing.
              </p>
            )}
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                <MessageSquare size={16} color="#4059E8" /> Recent Signed Messages
              </div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 280, overflowY: 'auto' }}>
              {data.recent_messages.slice(0, 8).map((msg) => (
                <div
                  key={msg.id}
                  style={{
                    padding: '9px 11px',
                    borderRadius: 9,
                    border: '1px solid var(--border-color)',
                    background: msg.verification_status === 'rejected' ? '#FFF0F1' : '#FAFBFD',
                    fontSize: 12,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, flexWrap: 'wrap' }}>
                    <span className="mono" style={{ fontWeight: 600, fontSize: 11 }}>
                      {msg.sender_id} → {msg.recipient_id}
                    </span>
                    <Badge tone={statusBadgeTone(msg.verification_status)}>{msg.verification_status}</Badge>
                  </div>
                  <div style={{ marginTop: 4, color: 'var(--text-secondary)' }}>{msg.content}</div>
                  <div className="mono" style={{ marginTop: 3, fontSize: 10.5, color: 'var(--text-muted)' }}>
                    {formatDateTime(msg.created_at)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
