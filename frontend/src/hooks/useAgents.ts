import { useQuery } from '@tanstack/react-query';
import { agentsApi } from '../services/agents';

export function useAgents(includeSynthetic = false) {
  return useQuery({
    queryKey: ['agents', { includeSynthetic }],
    queryFn: () => agentsApi.list(includeSynthetic),
  });
}

export function useAgentHistory(agentId?: string | null) {
  return useQuery({
    queryKey: ['agent-history', agentId],
    queryFn: () => agentsApi.history(agentId!),
    enabled: Boolean(agentId),
  });
}
