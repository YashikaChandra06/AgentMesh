import React, { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Swords, ShieldCheck, CheckCircle2 } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { AttackCard } from '../components/security/AttackCard';
import { Badge } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { useToast } from '../components/common/Toast';
import { securityApi } from '../services/security';
import { formatDateTime, formatError } from '../services/api';
import type { AttackResult, RunAllAttacksResult } from '../types/security';

export function AttackSimulator() {
  const [impAttacker, setImpAttacker] = useState('SYN-ATK-IMP-001');
  const [revAttacker, setRevAttacker] = useState('SYN-SYB-001');
  const [badAttacker, setBadAttacker] = useState('SYN-ATK-BAD-001');

  const [impResult, setImpResult] = useState<AttackResult | null>(null);
  const [revResult, setRevResult] = useState<AttackResult | null>(null);
  const [badResult, setBadResult] = useState<AttackResult | null>(null);
  const [fullReport, setFullReport] = useState<RunAllAttacksResult | null>(null);

  const toast = useToast();
  const qc = useQueryClient();

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['overview'] });
    qc.invalidateQueries({ queryKey: ['security-events'] });
    qc.invalidateQueries({ queryKey: ['reputation'] });
    qc.invalidateQueries({ queryKey: ['audit-logs'] });
    qc.invalidateQueries({ queryKey: ['agents'] });
  };

  const impMut = useMutation({
    mutationFn: () => securityApi.runImpersonation({ attacker_id: impAttacker, target_agent_id: 'AGENT-SEC-002' }),
    onSuccess: (res) => {
      setImpResult(res);
      invalidate();
      toast.push('success', 'Impersonation blocked', res.defense_summary);
    },
    onError: (e) => toast.push('error', 'Simulation error', formatError(e)),
  });

  const revMut = useMutation({
    mutationFn: () => securityApi.runFakeReviews({ attacker_id: revAttacker, target_agent_id: 'SYN-TGT-REV-001' }),
    onSuccess: (res) => {
      setRevResult(res);
      invalidate();
      toast.push('success', 'Fake-review attack mitigated', res.defense_summary);
    },
    onError: (e) => toast.push('error', 'Simulation error', formatError(e)),
  });

  const badMut = useMutation({
    mutationFn: () => securityApi.runBadWork({ attacker_id: badAttacker }),
    onSuccess: (res) => {
      setBadResult(res);
      invalidate();
      toast.push('success', 'Bad work rejected', res.defense_summary);
    },
    onError: (e) => toast.push('error', 'Simulation error', formatError(e)),
  });

  const allMut = useMutation({
    mutationFn: securityApi.runAll,
    onSuccess: (report) => {
      setFullReport(report);
      report.results.forEach((r) => {
        if (r.attack_type === 'impersonation') setImpResult(r);
        if (r.attack_type === 'fake_reviews') setRevResult(r);
        if (r.attack_type === 'bad_work') setBadResult(r);
      });
      invalidate();
      toast.push(
        report.all_defended ? 'success' : 'warning',
        'Security test suite finished',
        report.summary
      );
    },
    onError: (e) => toast.push('error', 'Suite failed', formatError(e)),
  });

  const runningAny = impMut.isPending || revMut.isPending || badMut.isPending || allMut.isPending;

  return (
    <PageContainer
      title="Attack Simulator"
      subtitle="Execute all three mandatory adversarial scenarios on isolated synthetic accounts to verify deterministic backend defenses."
      actions={
        <Button variant="danger" disabled={runningAny} onClick={() => allMut.mutate()}>
          <Swords size={15} /> {allMut.isPending ? 'Running All Tests…' : 'RUN ALL SECURITY TESTS'}
        </Button>
      }
    >
      <div className="callout callout-blue">
        <ShieldCheck size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <strong>Isolated Synthetic Harness:</strong> All simulations run against synthetic red-team accounts and synthetic tasks. Core agent reputations (Requirements Analyst, Security Auditor, QA Validator) are never penalized for impersonation attempts targeting them.
        </div>
      </div>

      {/* Consolidated Report after RUN ALL */}
      {fullReport && (
        <div className="card" style={{ borderLeft: `4px solid ${fullReport.all_defended ? '#12A88A' : '#DC5362'}` }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <CheckCircle2 size={22} color="#12A88A" />
              <div>
                <h2 style={{ fontSize: 18 }}>Security Verification Report</h2>
                <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{fullReport.summary}</p>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <Badge tone="teal">
                {fullReport.blocked_count}/{fullReport.total_attacks} DEFENDED
              </Badge>
              <span className="mono" style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
                {formatDateTime(fullReport.executed_at)}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Three Mandatory Attack Cards */}
      <div className="grid-3">
        <AttackCard
          code="ATTACK 01"
          title="Impersonation"
          description="A synthetic attacker forges a task approval claiming to be Security Auditor (AGENT-SEC-002) using an invalid HMAC-SHA256 signing secret."
          defenseMechanism="Server-side HMAC-SHA256 signature verification checks the claimed sender's registered secret. Invalid signatures are rejected and attributed only to the actual sender."
          attackerOptions={[
            { value: 'SYN-ATK-IMP-001', label: 'Rogue Spoofer (SYN-ATK-IMP-001)' },
            { value: 'SYN-ATK-IMP-002', label: 'Spoof Bot B (SYN-ATK-IMP-002)' },
          ]}
          selectedAttacker={impAttacker}
          onSelectAttacker={setImpAttacker}
          onTrigger={() => impMut.mutate()}
          loading={impMut.isPending}
          result={impResult}
        />

        <AttackCard
          code="ATTACK 02"
          title="Fake Reviews"
          description="A coordinated group of synthetic Sybil accounts attempts self-reviews, duplicate task reviews, ineligible non-participant ratings, and burst 5-star boosts."
          defenseMechanism="Task-linked review eligibility, one-review-per-participant uniqueness, self-review blocking, and shared origin-cluster burst detection prevent reputation inflation."
          limitationNote="Honest limitation: duplicate checking and cluster heuristics mitigate basic Sybil bursts, but do not completely eliminate Sybil attacks using isolated infrastructure without external identity proofing."
          attackerOptions={[
            { value: 'SYN-SYB-001', label: 'Sybil Reviewer 1 (SYN-SYB-001)' },
            { value: 'SYN-SYB-009', label: 'Sybil Cluster Alt (SYN-SYB-009)' },
          ]}
          selectedAttacker={revAttacker}
          onSelectAttacker={setRevAttacker}
          onTrigger={() => revMut.mutate()}
          loading={revMut.isPending}
          result={revResult}
        />

        <AttackCard
          code="ATTACK 03"
          title="Bad Work"
          description="A faulty worker agent submits a 'ready' release verdict with missing evidence, short summary, out-of-range confidence, and claims 0 failed tests when 4 actually failed."
          defenseMechanism="Deterministic independent verification checks schema completeness, evidence citations, numeric bounds, and cross-checks claims against task evidence."
          attackerOptions={[
            { value: 'SYN-ATK-BAD-001', label: 'Faulty Worker (SYN-ATK-BAD-001)' },
            { value: 'SYN-ATK-BAD-002', label: 'Low-Effort Bot (SYN-ATK-BAD-002)' },
          ]}
          selectedAttacker={badAttacker}
          onSelectAttacker={setBadAttacker}
          onTrigger={() => badMut.mutate()}
          loading={badMut.isPending}
          result={badResult}
        />
      </div>

      {/* Detailed Attack Breakdown Tables when results exist */}
      {revResult && Array.isArray(revResult.details.attempts) && (
        <div className="card">
          <div className="card-title" style={{ marginBottom: 10 }}>Attack 02 — Review Attempt Breakdown</div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Reviewer</th>
                  <th>Scenario</th>
                  <th>Outcome</th>
                  <th>Defense Reason</th>
                </tr>
              </thead>
              <tbody>
                {(revResult.details.attempts as Array<{ review_id: string; reviewer_id: string; scenario: string; accepted: boolean; reasons: string[] }>).map((a) => (
                  <tr key={a.review_id}>
                    <td className="mono" style={{ fontSize: 12 }}>{a.reviewer_id}</td>
                    <td style={{ fontWeight: 500 }}>{a.scenario}</td>
                    <td><Badge tone={a.accepted ? 'amber' : 'teal'}>{a.accepted ? 'Baseline' : 'Blocked'}</Badge></td>
                    <td style={{ fontSize: 12.5 }}>{a.reasons.join('; ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {badResult && Array.isArray(badResult.details.failed_checks) && (
        <div className="card">
          <div className="card-title" style={{ marginBottom: 10 }}>Attack 03 — Failed Verification Checks</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
            {(badResult.details.failed_checks as string[]).map((chk, idx) => (
              <div key={idx} className="callout callout-red" style={{ padding: '8px 12px', fontSize: 12.5 }}>
                <span className="mono">{chk}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </PageContainer>
  );
}
