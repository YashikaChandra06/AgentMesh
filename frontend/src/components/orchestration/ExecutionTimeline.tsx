import React from 'react';
import { CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react';
import { formatDateTime } from '../../services/api';
import type { StepState } from '../../types/task';

export function ExecutionTimeline({ steps }: { steps: StepState[] }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {steps.map((s) => {
        const done = s.status === 'completed' || s.status === 'verified';
        const active = s.status === 'in_progress';
        const failed = s.status === 'failed';
        return (
          <div
            key={s.step}
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              gap: 12,
              padding: '10px 12px',
              borderRadius: 10,
              background: done ? '#F6FCF9' : active ? '#F5F7FF' : failed ? '#FFF7F8' : '#FAFBFD',
              border: '1px solid var(--border-color)',
            }}
          >
            <div style={{ marginTop: 2, flexShrink: 0 }}>
              {done ? (
                <CheckCircle2 size={16} color="#12A88A" />
              ) : active ? (
                <Loader2 size={16} color="#4059E8" />
              ) : failed ? (
                <XCircle size={16} color="#DC5362" />
              ) : (
                <Clock size={16} color="#8C98AC" />
              )}
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
                <span style={{ fontWeight: 600, fontSize: 13 }}>
                  <span className="mono" style={{ color: 'var(--text-muted)', marginRight: 6 }}>
                    0{s.step}
                  </span>
                  {s.label}
                </span>
                {s.updated_at && (
                  <span className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                    {formatDateTime(s.updated_at)}
                  </span>
                )}
              </div>
              {s.detail && (
                <div style={{ fontSize: 12.5, color: 'var(--text-secondary)', marginTop: 3 }}>
                  {s.detail}
                </div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
