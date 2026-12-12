import { API } from '@/config';

/** Posts audio or JSON to the backend. Throws its own words when it refuses. */
export async function post<T>(path: string, body?: Float32Array<ArrayBuffer> | object): Promise<T> {
  const json = body !== undefined && !ArrayBuffer.isView(body);
  const response = await fetch(`${API}/${path}`, {
    method: 'POST',
    headers: json ? { 'Content-Type': 'application/json' } : undefined,
    body: json ? JSON.stringify(body) : (body as Float32Array<ArrayBuffer> | undefined),
  });
  if (response.status === 502) throw new Error('The backend is not running.');
  const reply = await response.json();
  if (!response.ok) throw new Error(reply.error);
  return reply as T;
}
