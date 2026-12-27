import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ShieldCheck, Swords } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { EmptyState } from '../components/common/EmptyState';
import { securityApi } from '../services/security';
import { formatDateTime, formatError } from '../services/api';

export function SecurityCenter() {
  const [filterType, setFilterType] = useState<string>('');
  const { data: events, isLoading, error, refetch } = useQuery({
    queryKey: ['security-events', filterType],
    queryFn: () => securityApi.listEvents(filterType || undefined),
  });

  const allEvents = events || [];
  const impCount = allEvents.filter((e) => e.attack_type === 'impersonation').length;
  const revCount = allEvents.filter((e) => e.attack_type === 'fake_reviews').length;
  const badCount = allEvents.filter((e) => e.attack_type === 'bad_work').length;
  const blockedCount = allEvents.filter((e) => e.detection_status === 'blocked').length;

  return (
    <PageContainer
      title="Security Center"
      subtitle="Monitor detected threats, cryptographic verification defenses, and attributed reputation penalties."
      actions={
        <Link to="/simulator">
          <Button variant="danger">
            <Swords size={15} /> Open Attack Simulator
          </Button>
        </Link>
      }
    >
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-label">Total Incidents</div>
          <div className="metric-value">{allEvents.length}</div>
          <div className="metric-note">Recorded in persistent DB</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Blocked / Mitigated</div>
          <div className="metric-value" style={{ color: '#12A88A' }}>{blockedCount}</div>
          <div className="metric-note">Deterministic defense</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Impersonation</div>
          <div className="metric-value" style={{ color: '#DC5362' }}>{impCount}</div>
          <div className="metric-note">HMAC-SHA256 verified</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Fake Reviews</div>
          <div className="metric-value" style={{ color: '#E9A23B' }}>{revCount}</div>
          <div className="metric-note">Eligibility & cluster check</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Bad Work</div>
          <div className="metric-value" style={{ color: '#4059E8' }}>{badCount}</div>
          <div className="metric-note">Independent validation</div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Security Event Feed</div>
            <div className="card-subtitle">Filter by attack category to inspect defense actions and evidence.</div>
          </div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {[
              { val: '', label: 'All Events' },
              { val: 'impersonation', label: 'Impersonation' },
              { val: 'fake_reviews', label: 'Fake Reviews' },
              { val: 'bad_work', label: 'Bad Work' },
            ].map((opt) => (
              <Button
                key={opt.val}
                size="sm"
                variant={filterType === opt.val ? 'primary' : 'secondary'}
                onClick={() => setFilterType(opt.val)}
              >
                {opt.label}
              </Button>
            ))}
          </div>
        </div>

        {isLoading ? (
          <LoadingState rows={3} height={70} />
        ) : error ? (
          <ErrorState message={formatError(error)} onRetry={() => refetch()} />
        ) : allEvents.length === 0 ? (
          <EmptyState
            icon={<ShieldCheck size={22} />}
            title="No security incidents logged"
            description="Run the three mandatory executable attack demonstrations in the Attack Simulator to populate verified security records."
            action={
              <Link to="/simulator">
                <Button variant="primary">Launch Attack Simulator</Button>
              </Link>
            }
          />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event ID</th>
                  <th>Category</th>
                  <th>Incident</th>
                  <th>Attacker</th>
                  <th>Target</th>
                  <th>Status</th>
                  <th>Rep Impact</th>
                  <th>Audit Ref</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {allEvents.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.id}</td>
                    <td><Badge tone={ev.attack_type === 'impersonation' ? 'red' : ev.attack_type === 'fake_reviews' ? 'amber' : 'blue'}>{ev.attack_type.replace('_', ' ')}</Badge></td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{ev.title}</div>
                      <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>{ev.defense_action}</div>
                    </td>
                    <td className="mono" style={{ fontSize: 12 }}>{ev.attacker_id}</td>
                    <td className="mono" style={{ fontSize: 12 }}>{ev.target_agent_id || ev.claimed_id || '—'}</td>
                    <td><Badge tone={statusBadgeTone(ev.detection_status)}>{ev.detection_status}</Badge></td>
                    <td className="mono" style={{ fontWeight: 700, color: ev.reputation_impact < 0 ? '#B42334' : '#202B45' }}>
                      {ev.reputation_impact > 0 ? `+${ev.reputation_impact}` : ev.reputation_impact}
                    </td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.audit_event_id || '—'}</td>
                    <td className="mono" style={{ fontSize: 11, whiteSpace: 'nowrap' }}>{formatDateTime(ev.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </PageContainer>
  );
}
