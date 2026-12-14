// Passes the browser's requests on to the Lucent API (the backend sends no CORS headers).
const BACKEND = 'http://127.0.0.1:8765';
const ALLOWED = {
  GET: /^(events|audio|health|promises|borrowers|tickets)$/,
  POST: /^(start|stop|audio|promises|collector\/tone|calls|calls\/C-\d+\/(audio|asked|mode|open|stop|reply|handoff)|tickets\/\d+\/close)$/,
};

type Context = { params: Promise<{ path: string[] }> };

/** Sends a comment first, so the browser sees the stream open without waiting for the first event. */
function openAtOnce(stream: ReadableStream<Uint8Array>) {
  return stream.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      start: (controller) => controller.enqueue(new TextEncoder().encode(': connected\n\n')),
    }),
  );
}

async function forward(method: keyof typeof ALLOWED, request: Request, { params }: Context) {
  const path = (await params).path.join('/');
  if (!ALLOWED[method].test(path)) return new Response('not found', { status: 404 });

  try {
    const upstream = await fetch(`${BACKEND}/${path}${new URL(request.url).search}`, {
      method,
      // Audio, a file or a little JSON; empty for the rest.
      headers: { 'Content-Type': request.headers.get('Content-Type') ?? 'application/octet-stream' },
      body: method === 'POST' ? await request.arrayBuffer() : undefined,
      signal: request.signal,
      cache: 'no-store',
    });
    const events = path === 'events' && upstream.ok && upstream.body;
    return new Response(events ? openAtOnce(upstream.body!) : upstream.body, {
      status: upstream.status,
      headers: {
        'Content-Type': upstream.headers.get('Content-Type') ?? 'text/plain',
        // no-transform stops compression, which would hold events back.
        'Cache-Control': 'no-cache, no-transform',
      },
    });
  } catch {
    return new Response('backend not running', { status: 502 });
  }
}

export const GET = (request: Request, context: Context) => forward('GET', request, context);
export const POST = (request: Request, context: Context) => forward('POST', request, context);
