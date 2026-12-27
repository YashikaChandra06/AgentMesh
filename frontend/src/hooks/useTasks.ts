import { useQuery } from '@tanstack/react-query';
import { tasksApi } from '../services/tasks';

export function useTasks(includeSynthetic = false) {
  return useQuery({
    queryKey: ['tasks', { includeSynthetic }],
    queryFn: () => tasksApi.list(includeSynthetic),
  });
}

export function useTaskDetail(taskId?: string | null) {
  return useQuery({
    queryKey: ['task', taskId],
    queryFn: () => tasksApi.get(taskId!),
    enabled: Boolean(taskId),
  });
}
