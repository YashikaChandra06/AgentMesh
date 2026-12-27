import React, { useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Handle,
  Position,
  MarkerType,
  type Node,
  type Edge,
} from '@xyflow/react';
import { CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react';
import type { StepState } from '../../types/task';

interface StepNodeData extends Record<string, unknown> {
  step: number;
  label: string;
  status: string;
  detail?: string;
}

function StepNode({ data }: { data: StepNodeData }) {
  const isDone = data.status === 'completed' || data.status === 'verified';
  const isActive = data.status === 'in_progress';
  const isFailed = data.status === 'failed';

  const border = isDone ? '#12A88A' : isActive ? '#4059E8' : isFailed ? '#DC5362' : '#CBD5E1';
  const bg = isDone ? '#E9F8F3' : isActive ? '#EEF2FF' : isFailed ? '#FFF0F1' : '#FFFFFF';
  const icon = isDone ? (
    <CheckCircle2 size={14} color="#12A88A" />
  ) : isActive ? (
    <Loader2 size={14} color="#4059E8" />
  ) : isFailed ? (
    <XCircle size={14} color="#DC5362" />
  ) : (
    <Clock size={14} color="#8C98AC" />
  );

  return (
    <div
      style={{
        width: 170,
        background: bg,
        border: `1.75px solid ${border}`,
        borderRadius: 11,
        padding: '9px 11px',
        fontFamily: 'var(--font-body)',
        boxShadow: '0 1px 4px rgba(32, 43, 69, 0.05)',
      }}
    >
      <Handle type="target" position={Position.Left} style={{ background: border, width: 7, height: 7 }} />
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
        <span className="mono" style={{ fontSize: 10.5, fontWeight: 600, color: '#64718A' }}>
          STEP {data.step}
        </span>
        {icon}
      </div>
      <div style={{ fontFamily: 'var(--font-heading)', fontWeight: 650, fontSize: 12.5, color: '#202B45' }}>
        {data.label}
      </div>
      <Handle type="source" position={Position.Right} style={{ background: border, width: 7, height: 7 }} />
    </div>
  );
}

const nodeTypes = { stepNode: StepNode };

export function AgentWorkflow({ steps }: { steps: StepState[] }) {
  const { nodes, edges } = useMemo(() => {
    const n: Node<StepNodeData>[] = steps.map((s, i) => ({
      id: `step-${s.step}`,
      type: 'stepNode',
      position: { x: (i % 4) * 205 + 16, y: Math.floor(i / 4) * 105 + 18 },
      data: {
        step: s.step,
        label: s.label,
        status: s.status,
        detail: s.detail,
      },
    }));

    const e: Edge[] = [];
    for (let i = 0; i < steps.length - 1; i++) {
      const done = steps[i].status === 'completed' || steps[i].status === 'verified';
      e.push({
        id: `e-${steps[i].step}-${steps[i + 1].step}`,
        source: `step-${steps[i].step}`,
        target: `step-${steps[i + 1].step}`,
        style: { stroke: done ? '#12A88A' : '#CBD5E1', strokeWidth: 2 },
        markerEnd: { type: MarkerType.ArrowClosed, color: done ? '#12A88A' : '#CBD5E1' },
      });
    }
    return { nodes: n, edges: e };
  }, [steps]);

  return (
    <div
      style={{
        height: 230,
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
        fitViewOptions={{ padding: 0.16 }}
        nodesDraggable={false}
        zoomOnScroll={false}
        panOnDrag={true}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#E2E8F0" gap={20} />
      </ReactFlow>
    </div>
  );
}
