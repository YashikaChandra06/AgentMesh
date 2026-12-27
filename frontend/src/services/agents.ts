import { api } from './api';
import type { Agent, AgentCreateInput, AgentHistory } from '../types/agent';

export const agentsApi = {
  list: async (includeSynthetic = false): Promise<Agent[]> => {
    const { data } = await api.get<Agent[]>('/agents', {
      params: { include_synthetic: includeSynthetic },
    });
    return data;
  },
  get: async (agentId: string): Promise<Agent> => {
    const { data } = await api.get<Agent>(`/agents/${agentId}`);
    return data;
  },
  create: async (payload: AgentCreateInput): Promise<Agent> => {
    const { data } = await api.post<Agent>('/agents', payload);
    return data;
  },
  update: async (agentId: string, payload: Partial<AgentCreateInput>): Promise<Agent> => {
    const { data } = await api.put<Agent>(`/agents/${agentId}`, payload);
    return data;
  },
  suspend: async (agentId: string, reason: string): Promise<Agent> => {
    const { data } = await api.post<Agent>(`/agents/${agentId}/suspend`, { reason });
    return data;
  },
  reactivate: async (agentId: string, reason: string): Promise<Agent> => {
    const { data } = await api.post<Agent>(`/agents/${agentId}/reactivate`, { reason });
    return data;
  },
  history: async (agentId: string): Promise<AgentHistory> => {
    const { data } = await api.get<AgentHistory>(`/agents/${agentId}/history`);
    return data;
  },
};
