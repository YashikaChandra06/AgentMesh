import React from 'react';
import { ShieldCheck, ShieldAlert, Play, AlertTriangle } from 'lucide-react';
import { Badge, statusBadgeTone } from '../common/Badge';
import { Button } from '../common/Button';
import type { AttackResult } from '../../types/security';

export function AttackCard({
  code,
  title,
  description,
  defenseMechanism,
  attackerOptions,
  selectedAttacker,
  onSelectAttacker,
  onTrigger,
  loading,
  result,
  limitationNote,
}: {
  code: string;
  title: string;
  description: string;
  defenseMechanism: string;
  attackerOptions: Array<{ value: string; label: string }>;
  selectedAttacker: string;
  onSelectAttacker: (val: string) => void;
  onTrigger: () => void;
  loading: boolean;
  result?: AttackResult | null;
  limitationNote?: string;
}) {
  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8 }}>
        <div>
          <span className="mono" style={{ fontSize: 11, fontWeight: 700, color: 'var(--color-danger)' }}>
            {code}
          </span>
          <h3 style={{ marginTop: 2, fontSize: 16 }}>{title}</h3>
        </div>
        {result ? (
          <Badge tone={result.blocked ? 'teal' : 'red'}>
            {result.blocked ? (
              <>
                <ShieldCheck size={12} /> Defended
              </>
            ) : (
              <>
                <ShieldAlert size={12} /> Unresolved
              </>
            )}
          </Badge>
        ) : (
          <Badge tone="amber">Ready to Test</Badge>
        )}
      </div>

      <p style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{description}</p>

      <div style={{ background: 'var(--bg-main)', padding: '10px 12px', borderRadius: 10, fontSize: 12.5 }}>
        <div style={{ fontWeight: 600, color: 'var(--text-main)', marginBottom: 3 }}>Active Defense</div>
        <div style={{ color: 'var(--text-secondary)' }}>{defenseMechanism}</div>
      </div>

      {limitationNote && (
        <div className="callout callout-amber" style={{ padding: '9px 11px', fontSize: 12 }}>
          <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: 2 }} />
          <span>{limitationNote}</span>
        </div>
      )}

      <div className="field">
        <label>Synthetic Attacker Account</label>
        <select value={selectedAttacker} onChange={(e) => onSelectAttacker(e.target.value)}>
          {attackerOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      <Button variant="danger" onClick={onTrigger} disabled={loading}>
        <Play size={14} /> {loading ? 'Executing Attack Simulation…' : `Run ${code}`}
      </Button>

      {result && (
        <div
          style={{
            borderTop: '1px solid var(--border-color)',
            paddingTop: 12,
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
            fontSize: 12.5,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6 }}>
            <span style={{ fontWeight: 600 }}>Execution Result</span>
            <Badge tone={statusBadgeTone(result.detection_status)}>{result.detection_status}</Badge>
          </div>
          <p style={{ color: 'var(--text-secondary)' }}>{result.defense_summary}</p>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <div style={{ background: 'var(--bg-subtle-danger)', padding: '7px 9px', borderRadius: 8 }}>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>Reputation Impact</div>
              <strong className="mono" style={{ color: 'var(--color-danger-text)', fontSize: 14 }}>
                {result.reputation_impact > 0 ? `+${result.reputation_impact}` : result.reputation_impact}
              </strong>
            </div>
            <div style={{ background: 'var(--bg-subtle-blue)', padding: '7px 9px', borderRadius: 8 }}>
              <div style={{ fontSize: 11, color: 'var(--text-secondary)' }}>Audit Reference</div>
              <strong className="mono" style={{ color: 'var(--color-primary)', fontSize: 12 }}>
                {result.audit_event_id}
              </strong>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
