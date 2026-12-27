import { useQuery } from '@tanstack/react-query';
import { securityApi } from '../services/security';

export function useAuditLogs(params: Record<string, string | number | undefined>) {
  return useQuery({
    queryKey: ['audit-logs', params],
    queryFn: () => securityApi.listAudit(params),
  });
}

export function useOverview() {
  return useQuery({
    queryKey: ['overview'],
    queryFn: securityApi.getOverview,
  });
}
