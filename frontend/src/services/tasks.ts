import { api } from './api';
import type { DiscoveryResult, TaskCreateInput, TaskDetail, TaskSummary } from '../types/task';

export const tasksApi = {
  list: async (includeSynthetic = false): Promise<TaskSummary[]> => {
    const { data } = await api.get<TaskSummary[]>('/tasks', {
      params: { include_synthetic: includeSynthetic },
    });
    return data;
  },
  get: async (taskId: string): Promise<TaskDetail> => {
    const { data } = await api.get<TaskDetail>(`/tasks/${taskId}`);
    return data;
  },
  create: async (payload: TaskCreateInput): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>('/tasks', payload);
    return data;
  },
  execute: async (taskId: string, maxSteps?: number): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/execute`, {
      max_steps: maxSteps ?? null,
    });
    return data;
  },
  approve: async (taskId: string, reason = ''): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/approve`, {
      reason,
      reviewer: 'Human Operator',
    });
    return data;
  },
  reject: async (taskId: string, reason = ''): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/reject`, {
      reason,
      reviewer: 'Human Operator',
    });
    return data;
  },
  pause: async (taskId: string, reason = 'Operator hold'): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/pause`, {
      reason,
      reviewer: 'Human Operator',
    });
    return data;
  },
  resume: async (taskId: string, reason = 'Resumed by operator'): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/resume`, {
      reason,
      reviewer: 'Human Operator',
    });
    return data;
  },
  cancel: async (taskId: string, reason = 'Cancelled by operator'): Promise<TaskDetail> => {
    const { data } = await api.post<TaskDetail>(`/tasks/${taskId}/cancel`, {
      reason,
      reviewer: 'Human Operator',
    });
    return data;
  },
  discoverMatch: async (payload: {
    title?: string;
    description?: string;
    required_capabilities: string[];
    include_synthetic?: boolean;
  }): Promise<DiscoveryResult> => {
    const { data } = await api.post<DiscoveryResult>('/discovery/match', payload);
    return data;
  },
};
