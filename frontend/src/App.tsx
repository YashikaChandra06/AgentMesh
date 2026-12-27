import React, { useState } from 'react';
import { Routes, Route } from 'react-router-dom';
import { Sidebar } from './components/layout/Sidebar';
import { Header } from './components/layout/Header';
import { Overview } from './pages/Overview';
import { AgentNetwork } from './pages/AgentNetwork';
import { AgentRegistry } from './pages/AgentRegistry';
import { TaskOrchestration } from './pages/TaskOrchestration';
import { TrustReputation } from './pages/TrustReputation';
import { SecurityCenter } from './pages/SecurityCenter';
import { AttackSimulator } from './pages/AttackSimulator';
import { AuditLogs } from './pages/AuditLogs';
import { Settings } from './pages/Settings';
import { useOverview } from './hooks/useAuditLogs';

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { data: overview } = useOverview();

  return (
    <div className="app-shell">
      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        environment={overview?.environment || 'DEMO / LOCAL'}
      />
      <div className="main-column">
        <Header
          onMenuClick={() => setSidebarOpen(true)}
          environment={overview?.environment || 'DEMO / LOCAL'}
          securityAlerts={overview?.security_activity || []}
        />
        <main style={{ flex: 1 }}>
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/network" element={<AgentNetwork />} />
            <Route path="/registry" element={<AgentRegistry />} />
            <Route path="/tasks" element={<TaskOrchestration />} />
            <Route path="/trust" element={<TrustReputation />} />
            <Route path="/security" element={<SecurityCenter />} />
            <Route path="/simulator" element={<AttackSimulator />} />
            <Route path="/audit" element={<AuditLogs />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
