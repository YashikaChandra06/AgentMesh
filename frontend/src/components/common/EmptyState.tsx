import React from 'react';
import { Inbox } from 'lucide-react';

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div
      style={{
        padding: '36px 20px',
        textAlign: 'center',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 10,
      }}
    >
      <div
        style={{
          width: 44,
          height: 44,
          borderRadius: 12,
          background: 'var(--bg-subtle-blue)',
          color: 'var(--color-primary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        {icon || <Inbox size={20} />}
      </div>
      <h3>{title}</h3>
      <p style={{ fontSize: 13, color: 'var(--text-secondary)', maxWidth: 420 }}>{description}</p>
      {action && <div style={{ marginTop: 6 }}>{action}</div>}
    </div>
  );
}
