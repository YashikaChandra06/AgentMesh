import { api } from './api';
import type {
  AttackResult,
  AuditListResponse,
  OverviewData,
  RunAllAttacksResult,
  SecurityEvent,
  SystemSettings,
} from '../types/security';

export const securityApi = {
  getOverview: async (): Promise<OverviewData> => {
    const { data } = await api.get<OverviewData>('/overview');
    return data;
  },
  listEvents: async (attackType?: string): Promise<SecurityEvent[]> => {
    const { data } = await api.get<SecurityEvent[]>('/security/events', {
      params: attackType ? { attack_type: attackType } : undefined,
    });
    return data;
  },
  runImpersonation: async (payload?: { attacker_id?: string; target_agent_id?: string }): Promise<AttackResult> => {
    const { data } = await api.post<AttackResult>('/security/attacks/impersonation', payload || {});
    return data;
  },
  runFakeReviews: async (payload?: { attacker_id?: string; target_agent_id?: string }): Promise<AttackResult> => {
    const { data } = await api.post<AttackResult>('/security/attacks/fake-reviews', payload || {});
    return data;
  },
  runBadWork: async (payload?: { attacker_id?: string; target_agent_id?: string }): Promise<AttackResult> => {
    const { data } = await api.post<AttackResult>('/security/attacks/bad-work', payload || {});
    return data;
  },
  runAll: async (): Promise<RunAllAttacksResult> => {
    const { data } = await api.post<RunAllAttacksResult>('/security/attacks/run-all');
    return data;
  },
  listAudit: async (params: Record<string, string | number | undefined>): Promise<AuditListResponse> => {
    const { data } = await api.get<AuditListResponse>('/audit', { params });
    return data;
  },
  getAuditExportUrl: (params: Record<string, string | undefined>): string => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    return `/api/audit/export?${qs.toString()}`;
  },
  getSettings: async (): Promise<SystemSettings> => {
    const { data } = await api.get<SystemSettings>('/settings');
    return data;
  },
  updateSettings: async (payload: Partial<SystemSettings>): Promise<SystemSettings> => {
    const { data } = await api.put<SystemSettings>('/settings', payload);
    return data;
  },
};
