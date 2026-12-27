import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Save, Sparkles } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { Badge } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { useToast } from '../components/common/Toast';
import { securityApi } from '../services/security';
import { formatError } from '../services/api';

export function Settings() {
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['settings'],
    queryFn: securityApi.getSettings,
  });

  const [form, setForm] = useState({
    initial_reputation: 70,
    reward_verified_task: 5,
    reward_high_quality: 3,
    penalty_failed_task: -8,
    penalty_impersonation: -25,
    penalty_review_manipulation: -15,
    min_discovery_score: 20,
    require_verified_identity: true,
  });

  useEffect(() => {
    if (data) {
      setForm({
        initial_reputation: data.initial_reputation,
        reward_verified_task: data.reward_verified_task,
        reward_high_quality: data.reward_high_quality,
        penalty_failed_task: data.penalty_failed_task,
        penalty_impersonation: data.penalty_impersonation,
        penalty_review_manipulation: data.penalty_review_manipulation,
        min_discovery_score: data.min_discovery_score,
        require_verified_identity: data.require_verified_identity,
      });
    }
  }, [data]);

  const toast = useToast();
  const qc = useQueryClient();

  const saveMut = useMutation({
    mutationFn: () => securityApi.updateSettings(form),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['settings'] });
      qc.invalidateQueries({ queryKey: ['reputation'] });
      qc.invalidateQueries({ queryKey: ['audit-logs'] });
      toast.push('success', 'Settings saved', 'Updated trust & discovery configuration persisted to database.');
    },
    onError: (e) => toast.push('error', 'Save failed', formatError(e)),
  });

  if (isLoading) {
    return (
      <PageContainer title="Settings" subtitle="Configure reputation deltas, discovery thresholds, and optional AI integration status.">
        <LoadingState rows={3} height={90} />
      </PageContainer>
    );
  }
  if (error || !data) {
    return (
      <PageContainer title="Settings" subtitle="Configure reputation deltas, discovery thresholds, and optional AI integration status.">
        <ErrorState message={formatError(error)} onRetry={() => refetch()} />
      </PageContainer>
    );
  }

  return (
    <PageContainer
      title="Settings"
      subtitle="Configure reputation policy values, autonomous discovery thresholds, and inspect runtime integration status."
      actions={
        <Button variant="primary" disabled={saveMut.isPending} onClick={() => saveMut.mutate()}>
          <Save size={15} /> {saveMut.isPending ? 'Saving…' : 'Save Policy'}
        </Button>
      }
    >
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Reputation Scoring Policy</div>
              <div className="card-subtitle">All score changes are deterministic and recorded with evidence.</div>
            </div>
          </div>
          <div className="form-grid">
            <div className="field">
              <label>Initial Agent Score</label>
              <input
                type="number"
                value={form.initial_reputation}
                onChange={(e) => setForm({ ...form, initial_reputation: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label>Verified Task Reward</label>
              <input
                type="number"
                value={form.reward_verified_task}
                onChange={(e) => setForm({ ...form, reward_verified_task: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label>High-Quality Review Reward</label>
              <input
                type="number"
                value={form.reward_high_quality}
                onChange={(e) => setForm({ ...form, reward_high_quality: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label>Failed Task Penalty</label>
              <input
                type="number"
                value={form.penalty_failed_task}
                onChange={(e) => setForm({ ...form, penalty_failed_task: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label>Impersonation Penalty</label>
              <input
                type="number"
                value={form.penalty_impersonation}
                onChange={(e) => setForm({ ...form, penalty_impersonation: Number(e.target.value) })}
              />
            </div>
            <div className="field">
              <label>Review Manipulation Penalty</label>
              <input
                type="number"
                value={form.penalty_review_manipulation}
                onChange={(e) => setForm({ ...form, penalty_review_manipulation: Number(e.target.value) })}
              />
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="card">
            <div className="card-header">
              <div className="card-title">Discovery & Identity Gate</div>
            </div>
            <div className="field" style={{ marginBottom: 14 }}>
              <label>Minimum Capability Match Score (%)</label>
              <input
                type="number"
                min={0}
                max={100}
                value={form.min_discovery_score}
                onChange={(e) => setForm({ ...form, min_discovery_score: Number(e.target.value) })}
              />
              <span className="field-hint">Agents scoring below this threshold are excluded with a logged reason.</span>
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: 9, fontSize: 13.5, cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={form.require_verified_identity}
                onChange={(e) => setForm({ ...form, require_verified_identity: e.target.checked })}
              />
              Require verified cryptographic identity during discovery
            </label>
          </div>

          <div className="card">
            <div className="card-header">
              <div className="card-title" style={{ display: 'flex', alignItems: 'center', gap: 7 }}>
                <Sparkles size={16} color="#4059E8" /> Optional Gemini Integration
              </div>
              <Badge tone={data.gemini_configured ? 'teal' : 'amber'}>
                {data.gemini_configured ? 'Configured' : 'Deterministic Fallback'}
              </Badge>
            </div>
            <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
              {data.gemini_configured
                ? `Gemini (${data.gemini_model}) is active for narrative summary polishing. Security decisions, signatures, verification checks, and reputation updates remain strictly deterministic.`
                : 'No GEMINI_API_KEY configured in backend/.env. AgentMesh is operating in full deterministic fallback mode — all collaboration, verification, and security defenses work without external AI keys.'}
            </p>
            <div style={{ marginTop: 10, fontSize: 12, color: 'var(--text-muted)' }} className="mono">
              Environment: {data.environment_label}
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
