import React from 'react';
import { Link } from 'react-router-dom';
import { Badge, statusBadgeTone } from '../common/Badge';
import { formatDateTime } from '../../services/api';
import type { TaskSummary } from '../../types/task';

export function RecentTasks({ tasks }: { tasks: TaskSummary[] }) {
  if (tasks.length === 0) {
    return (
      <div style={{ padding: '20px 0', textAlign: 'center', color: 'var(--text-secondary)', fontSize: 13 }}>
        No tasks executed yet. Submit a release readiness assessment in Task Orchestration.
      </div>
    );
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            <th>Task ID</th>
            <th>Title</th>
            <th>Assigned Agents</th>
            <th>Status</th>
            <th>Started</th>
            <th>Completed</th>
            <th>Final Decision</th>
          </tr>
        </thead>
        <tbody>
          {tasks.map((task) => (
            <tr key={task.id}>
              <td className="mono" style={{ fontSize: 12, whiteSpace: 'nowrap' }}>
                <Link
                  to={`/tasks?task=${encodeURIComponent(task.id)}`}
                  style={{ color: 'var(--color-primary)', fontWeight: 600 }}
                >
                  {task.id}
                </Link>
              </td>
              <td style={{ fontWeight: 500, minWidth: 200 }}>{task.title}</td>
              <td>
                <div className="tag-row">
                  {task.assigned_agents.length === 0 ? (
                    <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>Pending discovery</span>
                  ) : (
                    task.assigned_agents.map((a) => (
                      <span key={a.agent_id} className="tag mono" style={{ fontSize: 11 }}>
                        {a.agent_id}
                      </span>
                    ))
                  )}
                </div>
              </td>
              <td>
                <Badge tone={statusBadgeTone(task.status)}>{task.status.replace(/_/g, ' ')}</Badge>
              </td>
              <td className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>
                {formatDateTime(task.started_at || task.created_at)}
              </td>
              <td className="mono" style={{ fontSize: 11.5, color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>
                {formatDateTime(task.completed_at)}
              </td>
              <td>
                {task.final_decision ? (
                  <Badge tone={statusBadgeTone(task.final_decision)}>{task.final_decision}</Badge>
                ) : (
                  <span style={{ color: 'var(--text-muted)', fontSize: 12 }}>In progress</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
