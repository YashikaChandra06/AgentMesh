import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { Badge, statusBadgeTone } from '../common/Badge';
import { formatDateTime } from '../../services/api';
import type { SecurityEvent } from '../../types/security';

export function SecurityActivity({ events }: { events: SecurityEvent[] }) {
  if (events.length === 0) {
    return (
      <div
        style={{
          padding: '24px 12px',
          textAlign: 'center',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 8,
        }}
      >
        <div
          style={{
            width: 40,
            height: 40,
            borderRadius: 10,
            background: 'var(--bg-subtle-teal)',
            color: 'var(--color-teal)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <ShieldCheck size={20} />
        </div>
        <div style={{ fontWeight: 600, fontSize: 13.5 }}>No security incidents detected</div>
        <div style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>
          Launch executable red-team scenarios in the{' '}
          <Link to="/simulator" style={{ color: 'var(--color-primary)', fontWeight: 600 }}>
            Attack Simulator
          </Link>
          .
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {events.map((ev) => (
        <div
          key={ev.id}
          style={{
            border: '1px solid var(--border-color)',
            borderLeft: `3px solid ${ev.detection_status === 'blocked' ? '#12A88A' : '#DC5362'}`,
            borderRadius: 10,
            padding: '11px 13px',
            background: '#FFFFFF',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 7, fontWeight: 600, fontSize: 13 }}>
              <ShieldAlert size={15} color="#DC5362" />
              <span>{ev.title}</span>
            </div>
            <Badge tone={statusBadgeTone(ev.detection_status)}>{ev.detection_status}</Badge>
          </div>
          <div style={{ marginTop: 6, display: 'flex', flexWrap: 'wrap', gap: 12, fontSize: 12, color: 'var(--text-secondary)' }}>
            <span>
              Attacker: <code className="mono">{ev.attacker_id}</code>
            </span>
            {ev.target_agent_id && (
              <span>
                Target: <code className="mono">{ev.target_agent_id}</code>
              </span>
            )}
            <span>
              Impact:{' '}
              <strong className="mono" style={{ color: ev.reputation_impact < 0 ? '#B42334' : '#202B45' }}>
                {ev.reputation_impact > 0 ? `+${ev.reputation_impact}` : ev.reputation_impact}
              </strong>
            </span>
          </div>
          <div className="mono" style={{ marginTop: 4, fontSize: 11, color: 'var(--text-muted)' }}>
            {ev.id} · {formatDateTime(ev.created_at)}
          </div>
        </div>
      ))}
    </div>
  );
}
