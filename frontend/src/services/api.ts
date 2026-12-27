import axios from 'axios';

export const api = axios.create({
  baseURL: '/api',
  timeout: 20000,
});

let cachedToken: string | null = null;
let sessionPromise: Promise<string> | null = null;

export async function ensureOperatorToken(): Promise<string> {
  if (cachedToken) return cachedToken;
  if (typeof window !== 'undefined') {
    const stored = window.sessionStorage.getItem('agentmesh_operator_token');
    if (stored) {
      cachedToken = stored;
      return stored;
    }
  }
  if (!sessionPromise) {
    sessionPromise = api
      .get<{ token: string }>('/auth/session')
      .then((res) => {
        cachedToken = res.data.token;
        if (typeof window !== 'undefined') {
          window.sessionStorage.setItem('agentmesh_operator_token', cachedToken);
        }
        return cachedToken;
      })
      .finally(() => {
        sessionPromise = null;
      });
  }
  return sessionPromise;
}

api.interceptors.request.use(async (config) => {
  const method = (config.method || 'get').toLowerCase();
  const isMutation = ['post', 'put', 'patch', 'delete'].includes(method);
  if (isMutation && !config.url?.includes('/auth/session')) {
    const token = await ensureOperatorToken();
    config.headers = config.headers || {};
    config.headers['X-Operator-Token'] = token;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    // Handle ephemeral secret rotation after backend restart
    if (err.response?.status === 401 && !err.config?._retried) {
      cachedToken = null;
      if (typeof window !== 'undefined') {
        window.sessionStorage.removeItem('agentmesh_operator_token');
      }
      const token = await ensureOperatorToken();
      err.config._retried = true;
      err.config.headers['X-Operator-Token'] = token;
      return api(err.config);
    }
    return Promise.reject(err);
  }
);

export function formatError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => d.msg || String(d)).join('; ');
    }
    return err.message || 'Network request failed';
  }
  return err instanceof Error ? err.message : 'Unexpected error occurred';
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}
