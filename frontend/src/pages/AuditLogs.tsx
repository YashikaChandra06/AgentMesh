import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Download, Search } from 'lucide-react';
import { PageContainer } from '../components/layout/PageContainer';
import { Badge, statusBadgeTone } from '../components/common/Badge';
import { Button } from '../components/common/Button';
import { LoadingState, ErrorState } from '../components/common/LoadingState';
import { EmptyState } from '../components/common/EmptyState';
import { useAuditLogs } from '../hooks/useAuditLogs';
import { securityApi } from '../services/security';
import { formatDateTime, formatError } from '../services/api';

export function AuditLogs() {
  const [params] = useSearchParams();
  const [search, setSearch] = useState(params.get('search') || '');
  const [category, setCategory] = useState('');
  const [outcome, setOutcome] = useState('');
  const [agentId, setAgentId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const queryParams = {
    search: search.trim() || undefined,
    category: category || undefined,
    outcome: outcome || undefined,
    agent_id: agentId.trim() || undefined,
    start_date: startDate || undefined,
    end_date: endDate || undefined,
    limit: 150,
  };

  const { data, isLoading, error, refetch } = useAuditLogs(queryParams);

  const exportUrl = securityApi.getAuditExportUrl({
    search: search.trim() || undefined,
    category: category || undefined,
    outcome: outcome || undefined,
    agent_id: agentId.trim() || undefined,
    start_date: startDate || undefined,
    end_date: endDate || undefined,
  });

  return (
    <PageContainer
      title="Audit Logs"
      subtitle="Immutable, persistent operational history covering registrations, discovery, signed messages, verification, security incidents, and human controls."
      actions={
        <a href={exportUrl} download="agentmesh-audit-logs.csv">
          <Button variant="secondary">
            <Download size={15} /> Export CSV
          </Button>
        </a>
      }
    >
      {/* Filters */}
      <div className="card card-compact">
        <div className="form-grid" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))' }}>
          <div className="field">
            <label>Search</label>
            <div className="header-search" style={{ maxWidth: 'none' }}>
              <Search size={14} color="#8C98AC" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="ID, description, actor..."
              />
            </div>
          </div>
          <div className="field">
            <label>Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">All categories</option>
              <option value="agent">Agent</option>
              <option value="identity">Identity</option>
              <option value="discovery">Discovery</option>
              <option value="task">Task</option>
              <option value="collaboration">Collaboration</option>
              <option value="verification">Verification</option>
              <option value="reputation">Reputation</option>
              <option value="security">Security</option>
              <option value="control">Human Control</option>
            </select>
          </div>
          <div className="field">
            <label>Outcome</label>
            <select value={outcome} onChange={(e) => setOutcome(e.target.value)}>
              <option value="">All outcomes</option>
              <option value="success">Success</option>
              <option value="blocked">Blocked</option>
              <option value="warning">Warning</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          <div className="field">
            <label>Agent ID</label>
            <input
              className="mono"
              value={agentId}
              onChange={(e) => setAgentId(e.target.value)}
              placeholder="AGENT-SEC-002"
            />
          </div>
          <div className="field">
            <label>From Date</label>
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div className="field">
            <label>To Date</label>
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">Persistent Events ({data?.total ?? 0})</div>
        </div>

        {isLoading ? (
          <LoadingState rows={5} height={46} />
        ) : error ? (
          <ErrorState message={formatError(error)} onRetry={() => refetch()} />
        ) : !data || data.items.length === 0 ? (
          <EmptyState title="No audit logs match filters" description="Clear filters or perform an action in the dashboard." />
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event ID</th>
                  <th>Timestamp</th>
                  <th>Category</th>
                  <th>Event Type</th>
                  <th>Actor</th>
                  <th>Target</th>
                  <th>Outcome</th>
                  <th>Task Ref</th>
                  <th>Description</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono" style={{ fontSize: 11.5, whiteSpace: 'nowrap' }}>{ev.id}</td>
                    <td className="mono" style={{ fontSize: 11, whiteSpace: 'nowrap', color: 'var(--text-secondary)' }}>
                      {formatDateTime(ev.timestamp)}
                    </td>
                    <td><Badge tone="blue">{ev.category}</Badge></td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.event_type}</td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.actor}</td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.target || '—'}</td>
                    <td><Badge tone={statusBadgeTone(ev.outcome)}>{ev.outcome}</Badge></td>
                    <td className="mono" style={{ fontSize: 11.5 }}>{ev.related_task_id || '—'}</td>
                    <td style={{ fontSize: 12.5, minWidth: 260 }}>{ev.description}</td>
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
