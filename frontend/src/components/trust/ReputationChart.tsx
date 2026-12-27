import React from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts';
import type { ReputationRanking } from '../../types/security';

export function ReputationChart({ rankings }: { rankings: ReputationRanking[] }) {
  const data = rankings.map((r) => ({
    name: r.name.replace(' (Synthetic)', ''),
    score: r.reputation_score,
    status: r.status,
    agentId: r.agent_id,
  }));

  if (data.length === 0) {
    return (
      <div style={{ padding: 24, textAlign: 'center', color: 'var(--text-secondary)', fontSize: 13 }}>
        No reputation data recorded yet.
      </div>
    );
  }

  return (
    <div style={{ width: '100%', height: 280 }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 12, fill: '#64718A' }}
            interval={0}
            angle={data.length > 4 ? -15 : 0}
            textAnchor={data.length > 4 ? 'end' : 'middle'}
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64718A' }} />
          <Tooltip
            contentStyle={{
              background: '#FFFFFF',
              border: '1px solid #E2E8F0',
              borderRadius: 10,
              boxShadow: '0 4px 14px rgba(32, 43, 69, 0.08)',
              fontSize: 12.5,
            }}
          />
          <Bar dataKey="score" name="Reputation Score" radius={[8, 8, 0, 0]} maxBarSize={56}>
            {data.map((entry) => (
              <Cell
                key={entry.agentId}
                fill={
                  entry.status === 'malicious'
                    ? '#DC5362'
                    : entry.status === 'suspended'
                    ? '#E9A23B'
                    : entry.score >= 70
                    ? '#12A88A'
                    : '#4059E8'
                }
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
