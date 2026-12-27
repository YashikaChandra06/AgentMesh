import { api } from './api';
import type { ReputationEventItem, ReputationOverview } from '../types/security';

export const reputationApi = {
  getOverview: async (): Promise<ReputationOverview> => {
    const { data } = await api.get<ReputationOverview>('/reputation');
    return data;
  },
  getHistory: async (agentId: string): Promise<ReputationEventItem[]> => {
    const { data } = await api.get<ReputationEventItem[]>(`/reputation/${agentId}/history`);
    return data;
  },
  submitReview: async (payload: {
    task_id: string;
    reviewer_id: string;
    target_agent_id: string;
    rating: number;
    comment: string;
  }) => {
    const { data } = await api.post('/reputation/reviews', payload);
    return data;
  },
};
