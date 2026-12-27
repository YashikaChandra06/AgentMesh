import React, { useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  MarkerType,
  type Node,
  type Edge,
} from '@xyflow/react';
import { ShieldCheck, AlertTriangle, Ban, ShieldAlert, Cpu } from 'lucide-react';
import type { Agent } from '../../types/agent';
import type { AgentMessageItem } from '../../types/task';

interface AgentNodeData extends Record<string, unknown> {
  label: string;
  sublabel: string;
  agentId: string;
  status: 'coordinator' | 'verified' | 'pending' | 'suspended' | 'malicious';
  reputation?: number;
  isSelected?: boolean;
}

const STATUS_STYLE: Record<
  AgentNodeData['status'],
  { bg: string; border: string; badgeBg: string; badgeColor: string; text: string; icon: React.ReactNode }
> = {
  coordinator: {
    bg: '#EEF2FF',
    border: '#4059E8',
    badgeBg: '#4059E8',
    badgeColor: '#FFFFFF',
    text: 'Hub',
    icon: <Cpu size={14} color="#4059E8" />,
  },
  verified: {
    bg: '#FFFFFF',
    border: '#12A88A',
    badgeBg: '#E9F8F3',
    badgeColor: '#168A66',
    text: 'Verified',
    icon: <ShieldCheck size={14} color="#12A88A" />,
  },
  pending: {
    bg: '#FFFFFF',
    border: '#E9A23B',
    badgeBg: '#FFF6E7',
    badgeColor: '#9E630B',
    text: 'Pending',
    icon: <AlertTriangle size={14} color="#E9A23B" />,
  },
  suspended: {
    bg: '#FFFDF8',
    border: '#CBD5E1',
    badgeBg: '#F1F5F9',
    badgeColor: '#64718A',
    text: 'Suspended',
    icon: <Ban size={14} color="#64718A" />,
  },
  malicious: {
    bg: '#FFF0F1',
    border: '#DC5362',
    badgeBg: '#FFFFFF',
    badgeColor: '#B42334',
    text: 'Malicious',
    icon: <ShieldAlert size={14} color="#DC5362" />,
  },
};

function MeshNode({ data }: { data: AgentNodeData }) {
  const s = STATUS_STYLE[data.status];
  return (
    <div
      style={{
        width: 210,
        background: s.bg,
        border: `${data.isSelected ? 2.5 : 1.75}px solid ${s.border}`,
        borderRadius: 12,
        padding: '10px 12px',
        boxShadow: data.isSelected
          ? '0 0 0 4px rgba(64, 89, 232, 0.14)'
          : '0 2px 8px rgba(32, 43, 69, 0.06)',
        fontFamily: 'var(--font-body)',
        cursor: 'pointer',
      }}
    >
      <Handle type="target" position={Position.Top} style={{ background: s.border, width: 8, height: 8 }} />
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 6, marginBottom: 6 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6, minWidth: 0 }}>
          {s.icon}
          <span
            style={{
              fontFamily: 'var(--font-heading)',
              fontWeight: 700,
              fontSize: 13,
              color: '#202B45',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
            }}
          >
            {data.label}
          </span>
        </div>
        <span
          style={{
            fontSize: 10.5,
            fontWeight: 700,
            background: s.badgeBg,
            color: s.badgeColor,
            padding: '2px 7px',
            borderRadius: 999,
            flexShrink: 0,
          }}
        >
          {s.text}
        </span>
      </div>
      <div style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: '#64718A' }}>{data.agentId}</div>
      <div
        style={{
          marginTop: 6,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          fontSize: 11.5,
          color: '#64718A',
        }}
      >
        <span>{data.sublabel}</span>
        {typeof data.reputation === 'number' && (
          <strong style={{ color: '#202B45', fontFamily: 'var(--font-mono)' }}>
            {data.reputation.toFixed(0)}/100
          </strong>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} style={{ background: s.border, width: 8, height: 8 }} />
    </div>
  );
}

const nodeTypes = { meshNode: MeshNode };

export function NetworkGraph({
  agents,
  messages = [],
  selectedId,
  onSelectAgent,
  height = 380,
}: {
  agents: Agent[];
  messages?: AgentMessageItem[];
  selectedId?: string | null;
  onSelectAgent?: (agent: Agent | null) => void;
  height?: number;
}) {
  const { nodes, edges } = useMemo(() => {
    const core = agents.filter((a) => !a.is_synthetic);
    const synthetic = agents.filter((a) => a.is_synthetic).slice(0, 4);

    const n: Node<AgentNodeData>[] = [
      {
        id: 'ORCHESTRATOR-CORE',
        type: 'meshNode',
        position: { x: 260, y: 20 },
        data: {
          label: 'Network Coordinator',
          sublabel: 'Policy & Verification',
          agentId: 'ORCHESTRATOR-CORE',
          status: 'coordinator',
          isSelected: selectedId === 'ORCHESTRATOR-CORE',
        },
      },
    ];

    const e: Edge[] = [];

    const coreSpacing = 245;
    const coreStartX = 260 - ((Math.max(core.length, 1) - 1) * coreSpacing) / 2;
    core.forEach((a, idx) => {
      const status: AgentNodeData['status'] =
        a.status === 'malicious'
          ? 'malicious'
          : a.status === 'suspended'
          ? 'suspended'
          : a.identity_status === 'verified'
          ? 'verified'
          : 'pending';

      n.push({
        id: a.id,
        type: 'meshNode',
        position: { x: coreStartX + idx * coreSpacing, y: 175 },
        data: {
          label: a.name,
          sublabel: a.status === 'active' ? 'Connected' : a.status,
          agentId: a.id,
          status,
          reputation: a.reputation_score,
          isSelected: selectedId === a.id,
        },
      });

      e.push({
        id: `coord-${a.id}`,
        source: 'ORCHESTRATOR-CORE',
        target: a.id,
        animated: a.status === 'active',
        style: {
          stroke: status === 'malicious' ? '#DC5362' : status === 'verified' ? '#12A88A' : '#94A3B8',
          strokeWidth: 2,
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: status === 'malicious' ? '#DC5362' : status === 'verified' ? '#12A88A' : '#94A3B8',
        },
      });
    });

    // Collaboration peer links between consecutive active core agents
    for (let i = 0; i < core.length - 1; i++) {
      e.push({
        id: `peer-${core[i].id}-${core[i + 1].id}`,
        source: core[i].id,
        target: core[i + 1].id,
        style: { stroke: '#6B83F5', strokeWidth: 1.5, strokeDasharray: '5 4' },
        label: 'Signed handoff',
        labelStyle: { fontSize: 10, fill: '#64718A', fontFamily: 'var(--font-body)' },
        labelBgStyle: { fill: '#FFFFFF' },
      });
    }

    // Synthetic / red-team agents shown on lower tier if present
    if (synthetic.length > 0) {
      const synStartX = 260 - ((synthetic.length - 1) * 235) / 2;
      synthetic.forEach((a, idx) => {
        const status: AgentNodeData['status'] =
          a.status === 'malicious' ? 'malicious' : a.status === 'suspended' ? 'suspended' : 'pending';
        n.push({
          id: a.id,
          type: 'meshNode',
          position: { x: synStartX + idx * 235, y: 315 },
          data: {
            label: a.name.replace(' (Synthetic)', ''),
            sublabel: 'Synthetic test',
            agentId: a.id,
            status,
            reputation: a.reputation_score,
            isSelected: selectedId === a.id,
          },
        });
        const hasRejected = messages.some(
          (m) => m.sender_id === a.id && m.verification_status === 'rejected'
        );
        e.push({
          id: `syn-${a.id}`,
          source: 'ORCHESTRATOR-CORE',
          target: a.id,
          style: {
            stroke: '#DC5362',
            strokeWidth: 1.5,
            strokeDasharray: '4 4',
          },
          label: hasRejected ? 'Blocked' : 'Isolated',
          labelStyle: { fontSize: 10, fill: '#B42334', fontWeight: 600 },
          labelBgStyle: { fill: '#FFF0F1' },
        });
      });
    }

    return { nodes: n, edges: e };
  }, [agents, messages, selectedId]);

  return (
    <div
      style={{
        height,
        width: '100%',
        background: '#FAFBFD',
        border: '1px solid var(--border-color)',
        borderRadius: 12,
        overflow: 'hidden',
      }}
    >
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        onNodeClick={(_e, node) => {
          if (!onSelectAgent) return;
          if (node.id === 'ORCHESTRATOR-CORE') {
            onSelectAgent(null);
            return;
          }
          const found = agents.find((a) => a.id === node.id) || null;
          onSelectAgent(found);
        }}
        nodesDraggable={true}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#E2E8F0" gap={22} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
