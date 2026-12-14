import { API } from '@/config';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}/${path}`, init);
  if (response.status === 502) throw new Error('The backend is not running.');
  const reply = await response.json();
  if (!response.ok) throw new Error(reply.error);
  return reply as T;
}

/** Both throw the backend's own words when it refuses. */
export const get = <T>(path: string) => request<T>(path);

export function post<T>(path: string, body?: Float32Array<ArrayBuffer> | object) {
  const json = body !== undefined && !ArrayBuffer.isView(body);
  return request<T>(path, {
    method: 'POST',
    headers: json ? { 'Content-Type': 'application/json' } : undefined,
    body: json ? JSON.stringify(body) : (body as Float32Array<ArrayBuffer> | undefined),
  });
}
