import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Bell, Menu, ShieldAlert, CheckCircle2 } from 'lucide-react';
import type { SecurityEvent } from '../../types/security';
import { formatDateTime } from '../../services/api';

export function Header({
  onMenuClick,
  environment = 'DEMO / LOCAL',
  securityAlerts = [],
}: {
  onMenuClick: () => void;
  environment?: string;
  securityAlerts?: SecurityEvent[];
}) {
  const [query, setQuery] = useState('');
  const [showNotifs, setShowNotifs] = useState(false);
  const navigate = useNavigate();

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    if (trimmed.toUpperCase().startsWith('AGENT-')) {
      navigate(`/registry?search=${encodeURIComponent(trimmed)}`);
    } else if (trimmed.toUpperCase().startsWith('TASK-')) {
      navigate(`/tasks?task=${encodeURIComponent(trimmed)}`);
    } else {
      navigate(`/audit?search=${encodeURIComponent(trimmed)}`);
    }
  };

  return (
    <header className="top-header">
      <div className="header-left">
        <button className="mobile-menu-btn" onClick={onMenuClick} aria-label="Open menu">
          <Menu size={19} />
        </button>

        <form className="header-search" onSubmit={handleSearch} role="search">
          <Search size={15} color="#8C98AC" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search agents, tasks, or audit events..."
            aria-label="Global search"
          />
        </form>
      </div>

      <div className="header-right">
        <div className="status-pill" title="Backend API connected and healthy">
          <span className="status-dot" />
          Network Healthy
        </div>

        <span className="env-badge">{environment}</span>

        <div style={{ position: 'relative' }}>
          <button
            className="icon-btn"
            onClick={() => setShowNotifs((v) => !v)}
            aria-label="View security notifications"
          >
            <Bell size={16} />
            {securityAlerts.length > 0 && (
              <span className="notif-count">{Math.min(securityAlerts.length, 9)}</span>
            )}
          </button>

          {showNotifs && (
            <div
              style={{
                position: 'absolute',
                right: 0,
                top: 44,
                width: 340,
                background: '#FFFFFF',
                border: '1px solid var(--border-color)',
                borderRadius: 12,
                boxShadow: 'var(--shadow-md)',
                zIndex: 70,
                overflow: 'hidden',
              }}
            >
              <div
                style={{
                  padding: '12px 14px',
                  borderBottom: '1px solid var(--border-color)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}
              >
                <strong style={{ fontSize: 13 }}>Security Notifications</strong>
                <button
                  style={{
                    border: 'none',
                    background: 'transparent',
                    color: 'var(--color-primary)',
                    fontSize: 12,
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                  onClick={() => {
                    setShowNotifs(false);
                    navigate('/security');
                  }}
                >
                  Open Security Center
                </button>
              </div>
              <div style={{ maxHeight: 300, overflowY: 'auto' }}>
                {securityAlerts.length === 0 ? (
                  <div style={{ padding: 20, textAlign: 'center', color: 'var(--text-secondary)', fontSize: 13 }}>
                    <CheckCircle2 size={20} color="#12A88A" style={{ marginBottom: 6 }} />
                    <div>No security incidents recorded yet.</div>
                  </div>
                ) : (
                  securityAlerts.slice(0, 5).map((ev) => (
                    <div
                      key={ev.id}
                      style={{
                        padding: '10px 14px',
                        borderBottom: '1px solid var(--border-color)',
                        display: 'flex',
                        gap: 10,
                        alignItems: 'flex-start',
                      }}
                    >
                      <ShieldAlert size={16} color="#DC5362" style={{ marginTop: 2, flexShrink: 0 }} />
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--text-main)' }}>
                          {ev.title}
                        </div>
                        <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 2 }} className="mono">
                          {ev.detection_status.toUpperCase()} · {formatDateTime(ev.created_at)}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        <div className="profile-chip">
          <div className="profile-avatar">HO</div>
          <span className="profile-name">Human Operator</span>
        </div>
      </div>
    </header>
  );
}
