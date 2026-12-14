const envApi = (import.meta as any).env?.VITE_API_URL as string | undefined;

export const API_BASE = envApi
  ? envApi.replace(/\/+$/, '')
  : typeof window !== 'undefined'
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : 'http://127.0.0.1:8000';

export const WS_BASE = API_BASE.replace(/^http:/i, 'ws:').replace(/^https:/i, 'wss:');
