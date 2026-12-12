// Passes the browser's requests on to the Lucent API (the backend sends no CORS headers).
const BACKEND = 'http://127.0.0.1:8765';

type Context = { params: Promise<{ path: string[] }> };

async function forward(request: Request, { params }: Context) {
  const path = (await params).path.join('/');
  try {
    return await fetch(`${BACKEND}/${path}${new URL(request.url).search}`, {
      method: request.method,
      headers: { 'Content-Type': request.headers.get('Content-Type') ?? 'application/octet-stream' },
      body: request.method === 'POST' ? await request.arrayBuffer() : undefined,
      cache: 'no-store',
    });
  } catch {
    return new Response('backend not running', { status: 502 });
  }
}

export { forward as GET, forward as POST };
