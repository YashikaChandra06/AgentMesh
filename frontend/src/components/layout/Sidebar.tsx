import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Network,
  Bot,
  Workflow,
  ShieldCheck,
  Award,
  Swords,
  ScrollText,
  Settings,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { group: 'Ecosystem', items: [
    { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
    { to: '/network', label: 'Agent Network', icon: Network },
    { to: '/registry', label: 'Agent Registry', icon: Bot },
    { to: '/tasks', label: 'Task Orchestration', icon: Workflow },
  ]},
  { group: 'Trust & Defense', items: [
    { to: '/trust', label: 'Trust & Reputation', icon: Award },
    { to: '/security', label: 'Security Center', icon: ShieldCheck },
    { to: '/simulator', label: 'Attack Simulator', icon: Swords },
  ]},
  { group: 'Governance', items: [
    { to: '/audit', label: 'Audit Logs', icon: ScrollText },
    { to: '/settings', label: 'Settings', icon: Settings },
  ]},
];

export function Sidebar({
  open,
  onClose,
  environment = 'DEMO / LOCAL',
}: {
  open: boolean;
  onClose: () => void;
  environment?: string;
}) {
  return (
    <>
      <div className={`sidebar-backdrop ${open ? 'open' : ''}`} onClick={onClose} />
      <aside className={`sidebar ${open ? 'open' : ''}`} aria-label="Main navigation">
        <div className="sidebar-brand">
          <div className="brand-mark" aria-hidden="true">
            <Network size={19} strokeWidth={2.3} />
          </div>
          <div style={{ minWidth: 0, flex: 1 }}>
            <div className="brand-title">AgentMesh</div>
            <div className="brand-tagline">Discover · Collaborate · Trust</div>
          </div>
          <button
            className="mobile-menu-btn"
            onClick={onClose}
            aria-label="Close navigation menu"
            style={{ border: 'none', background: 'transparent' }}
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map((section) => (
            <div key={section.group}>
              <div className="nav-section-label">{section.group}</div>
              {section.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    onClick={onClose}
                    className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                  >
                    <Icon size={17} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ fontWeight: 600, color: 'var(--text-main)', marginBottom: 3 }}>
            Human Supervision Active
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>
            HMAC-SHA256 verified mesh · <span className="mono">{environment}</span>
          </div>
        </div>
      </aside>
    </>
  );
}
