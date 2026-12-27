import React from 'react';

export type BadgeTone = 'blue' | 'teal' | 'green' | 'amber' | 'red' | 'neutral';

export function Badge({
  children,
  tone = 'neutral',
  className = '',
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return <span className={`badge badge-${tone} ${className}`}>{children}</span>;
}

export function statusBadgeTone(status: string): BadgeTone {
  const s = (status || '').toLowerCase();
  if (['active', 'verified', 'pass', 'completed', 'ready', 'ready for release', 'approved', 'success'].includes(s)) {
    return 'teal';
  }
  if (['blocked', 'mitigated'].includes(s)) {
    return 'teal';
  }
  if (['executing', 'verifying', 'discovered', 'assigned', 'in_progress', 'running', 'submitted', 'info'].includes(s)) {
    return 'blue';
  }
  if (['pending', 'warning', 'paused', 'suspended', 'needs_human_review', 'needs human review', 'needs_review', 'detected', 'medium'].includes(s)) {
    return 'amber';
  }
  if (['malicious', 'revoked', 'fail', 'failed', 'not ready', 'not_ready', 'rejected', 'cancelled', 'critical', 'high', 'unresolved'].includes(s)) {
    return 'red';
  }
  return 'neutral';
}
