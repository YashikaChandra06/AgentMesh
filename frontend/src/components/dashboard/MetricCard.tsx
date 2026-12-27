import React from 'react';

export function MetricCard({
  icon,
  iconBg,
  iconColor,
  label,
  value,
  note,
  trend,
}: {
  icon: React.ReactNode;
  iconBg: string;
  iconColor: string;
  label: string;
  value: string | number;
  note: string;
  trend?: string;
}) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <div className="metric-icon" style={{ background: iconBg, color: iconColor }}>
          {icon}
        </div>
        {trend && (
          <span
            style={{
              fontSize: 11.5,
              fontWeight: 600,
              color: iconColor,
              background: iconBg,
              padding: '3px 8px',
              borderRadius: 999,
            }}
          >
            {trend}
          </span>
        )}
      </div>
      <div>
        <div className="metric-value">{value}</div>
        <div className="metric-label" style={{ marginTop: 4 }}>
          {label}
        </div>
        <div className="metric-note" style={{ marginTop: 3 }}>
          {note}
        </div>
      </div>
    </div>
  );
}
