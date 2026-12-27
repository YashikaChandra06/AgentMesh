import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Award, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { ReputationChart } from '../components/trust/ReputationChart';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { reputationApi } from '../services/reputation';
import { formatDateTime, formatError } from '../services/api';

export function TrustReputation() {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['reputation'],
    queryFn: reputationApi.getOverview,
  });

  if (isLoading) {
    return (
      <PageContainer title="Trust & Reputation" subtitle="Transparent, evidence-backed trust scores and review integrity.">
        <LoadingState rows={4} height={80} />
      </PageContainer>
    );
  }
  if (error || !data) {
    return (
      <PageContainer title="Trust & Reputation" subtitle="Transparent, evidence-backed trust scores and review integrity.">
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      </PageContainer>
    );
  }

  return (
    <PageContainer
      title="Trust & Reputation"
      subtitle="Reputation changes require verified outcomes or confirmed attribution — unverified allegations never penalize agents."
    >
      {/* Scoring Rules Summary */}
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-label">Initial Baseline</div>
          <div className="metric-value">{data.config.initial_reputation}</div>
          <div className="metric-note">Starting score (/100)</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Verified Task</div>
          <div className="metric-value" style={{ color: '#168A66' }}>+{data.config.reward_verified_task}</div>
          <div className="metric-note">Passed independent checks</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">High-Quality Peer Review</div>
          <div className="metric-value" style={{ color: '#12A88A' }}>+{data.config.reward_high_quality}</div>
          <div className="metric-note">Eligible task participants only</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Failed Verification</div>
          <div className="metric-value" style={{ color: '#E9A23B' }}>{data.config.penalty_failed_task}</div>
          <div className="metric-note">Bad-work rejection penalty</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Confirmed Attack</div>
          <div className="metric-value" style={{ color: '#DC5362' }}>{data.config.penalty_impersonation}</div>
          <div className="metric-note">Impersonation ({data.config.penalty_review_manipulation} review fraud)</div>
        </div>
      </div>

      {/* Chart + Ranking */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                <Award size={17} color="#4059E8" /> Trust Standing Distribution
              </div>
              <div className="card-subtitle">Real scores across registered and synthetic test accounts.</div>
            </div>
          </div>
          <ReputationChart rankings={data.rankings} />
        </div>

        <div className="card">
          <div className="card-header">
            <div className="card-title">Agent Trust Ranking</div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Agent</th>
                  <th>Score</th>
                  <th>Prev</th>
                  <th>Net</th>
                  <th>Reviews</th>
                </tr>
              </thead>
              <tbody>
                {data.rankings.map((r) => (
                  <tr key={r.agent_id}>
                    <td className="mono" style={{ fontWeight: 700 }}>{r.rank}</td>
                    <td>
                      <div style={{ fontWeight: 600 }}>
                        {r.name} {r.is_synthetic && <Badge tone="neutral">syn</Badge>}
                      </div>
                      <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{r.agent_id}</div>
                    </td>
                    <td className="mono" style={{ fontWeight: 700 }}>{r.reputation_score.toFixed(1)}</td>
                    <td className="mono" style={{ color: 'var(--text-secondary)' }}>{r.previous_score.toFixed(1)}</td>
                    <td
                      className="mono"
                      style={{ fontWeight: 700, color: r.net_change > 0 ? '#168A66' : r.net_change < 0 ? '#B42334' : '#64718A' }}
                    >
                      {r.net_change > 0 ? `+${r.net_change.toFixed(1)}` : r.net_change.toFixed(1)}
                    </td>
                    <td className="mono" style={{ fontSize: 12 }}>
                      <span style={{ color: '#168A66' }}>{r.accepted_reviews} ok</span> /{' '}
                      <span style={{ color: '#B42334' }}>{r.rejected_reviews} blk</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Reputation Change Ledger */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Evidence-Backed Reputation Ledger</div>
            <div className="card-subtitle">Every trust adjustment records previous score, delta, reason, and evidence reference.</div>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event ID</th>
                <th>Agent</th>
                <th>Type</th>
                <th>Change</th>
                <th>Verification</th>
                <th>Evidence Ref</th>
                <th>Reason</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_events.map((e) => (
                <tr key={e.id}>
                  <td className="mono" style={{ fontSize: 11.5 }}>{e.id}</td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{e.agent_name || e.agent_id}</div>
                    <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>{e.agent_id}</div>
                  </td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{e.event_type}</td>
                  <td className="mono" style={{ fontWeight: 700, whiteSpace: 'nowrap', color: e.delta > 0 ? '#168A66' : e.delta < 0 ? '#B42334' : '#64718A' }}>
                    {e.previous_score.toFixed(1)} → {e.new_score.toFixed(1)} ({e.delta > 0 ? `+${e.delta.toFixed(1)}` : e.delta.toFixed(1)})
                  </td>
                  <td><Badge tone={statusBadgeTone(e.verification_status)}>{e.verification_status}</Badge></td>
                  <td className="mono" style={{ fontSize: 11.5 }}>{e.evidence_ref}</td>
                  <td style={{ fontSize: 12.5 }}>{e.reason}</td>
                  <td className="mono" style={{ fontSize: 11, whiteSpace: 'nowrap' }}>{formatDateTime(e.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Review Eligibility & Fraud Log */}
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Peer Review Provenance & Fraud Detection</div>
            <div className="card-subtitle">
              Blocks self-reviews, non-participant reviews, duplicates, and coordinated cluster bursts.
            </div>
          </div>
        </div>
        {data.recent_reviews.length === 0 ? (
          <div style={{ fontSize: 13, color: 'var(--text-secondary)', padding: '12px 0' }}>
            No reviews submitted yet. Trigger Attack 02 (Fake Reviews) in the Attack Simulator to inspect live review rejection records.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Reviewer</th>
                  <th>Target</th>
                  <th>Rating</th>
                  <th>Outcome</th>
                  <th>Cluster</th>
                  <th>Reason / Notes</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_reviews.map((r) => (
                  <tr key={r.id}>
                    <td className="mono" style={{ fontSize: 12 }}>{r.reviewer_id}</td>
                    <td className="mono" style={{ fontSize: 12 }}>{r.target_agent_id}</td>
                    <td className="mono" style={{ fontWeight: 700 }}>{r.rating.toFixed(1)}/5</td>
                    <td>
                      <Badge tone={r.accepted ? 'teal' : 'red'}>
                        {r.accepted ? <><CheckCircle2 size={12} /> Accepted</> : <><ShieldAlert size={12} /> Blocked</>}
                      </Badge>
                    </td>
                    <td className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)' }}>
                      {r.provenance_fingerprint || '—'}
                    </td>
                    <td style={{ fontSize: 12.5 }}>{r.rejection_reason || r.comment}</td>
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
