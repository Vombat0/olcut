import { NextRequest, NextResponse } from 'next/server';

const COMPUTE_API_URL =
  process.env.COMPUTE_API_URL || 'http://localhost:8000';

function computePath(pathname: string): string {
  // pathname example: /api/compute/datasets or /api/compute/analyses/catalog
  const prefix = '/api/compute/';
  const idx = pathname.indexOf(prefix);
  if (idx === -1) return '';
  return pathname.slice(idx + prefix.length);
}

function buildUrl(path: string): string {
  const base = COMPUTE_API_URL.replace(/\/$/, '');
  const p = path.replace(/^\//, '');
  // Compute servisi rotaları /api önekiyle yayınlar (bkz. docs/api-contract-v1.md §5).
  // Tarayıcı /api/compute/datasets -> compute /api/datasets
  return `${base}/api/${p}`;
}

async function forwardRequest(
  req: NextRequest,
  path: string
): Promise<NextResponse> {
  const url = buildUrl(path);
  console.log('[proxy] Forwarding', req.method, '->', url);
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 60_000);

  try {
    const headers: Record<string, string> = {};
    req.headers.forEach((value, key) => {
      // next.js sets host automatically; skip hop-by-hop headers
      const lower = key.toLowerCase();
      if (
        lower === 'host' ||
        lower === 'content-length' ||
        lower === 'transfer-encoding'
      ) {
        return;
      }
      headers[lower] = value;
    });

    const method = req.method?.toUpperCase();
    const hasBody = method === 'POST' || method === 'PUT' || method === 'PATCH' || method === 'DELETE';
    const init: RequestInit = {
      method: req.method,
      headers,
      signal: controller.signal,
      ...(hasBody ? { duplex: 'half' as const, body: req.body } : {}),
    };

    console.log('[proxy] Fetching...');
    const computeRes = await fetch(url, init);
    console.log('[proxy] Response:', computeRes.status);
    clearTimeout(timeoutId);

    const responseHeaders: Record<string, string> = {};
    computeRes.headers.forEach((value, key) => {
      const lower = key.toLowerCase();
      if (lower === 'transfer-encoding' || lower === 'connection') {
        return;
      }
      responseHeaders[lower] = value;
    });

    // Read body as ArrayBuffer to preserve content-type and binary
    const body = await computeRes.arrayBuffer();

    return new NextResponse(body, {
      status: computeRes.status,
      statusText: computeRes.statusText,
      headers: responseHeaders,
    });
  } catch (error) {
    clearTimeout(timeoutId);

    if (error instanceof DOMException && error.name === 'AbortError') {
      return NextResponse.json(
        {
          error: {
            code: 'COMPUTE_UNAVAILABLE',
            message_tr:
              'Hesaplama servisine ulaşılamadı. Servisin çalıştığını kontrol edin.',
          },
        },
        { status: 504 }
      );
    }

    const isConnectionError =
      ((error as Error) as any)?.code === 'ECONNREFUSED' ||
      (error as Error)?.message?.includes('fetch') ||
      (error as Error)?.message?.includes('connect');

    if (isConnectionError) {
      return NextResponse.json(
        {
          error: {
            code: 'COMPUTE_UNAVAILABLE',
            message_tr:
              'Hesaplama servisine ulaşılamadı. Servisin çalıştığını kontrol edin.',
          },
        },
        { status: 503 }
      );
    }

    return NextResponse.json(
      {
        error: {
          code: 'UNKNOWN_ERROR',
          message_tr: 'Beklenmeyen bir ara sunucu hatası oluştu.',
        },
      },
      { status: 502 }
    );
  }
}

export async function GET(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  return forwardRequest(req, path.join('/'));
}

export async function POST(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  return forwardRequest(req, path.join('/'));
}

export async function DELETE(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  return forwardRequest(req, path.join('/'));
}

export async function PUT(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  return forwardRequest(req, path.join('/'));
}

export async function PATCH(
  req: NextRequest,
  { params }: { params: Promise<{ path: string[] }> }
) {
  const { path } = await params;
  return forwardRequest(req, path.join('/'));
}
