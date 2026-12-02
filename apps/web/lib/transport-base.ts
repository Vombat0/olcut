/* eslint-disable @typescript-eslint/no-explicit-any */

export type Transport = (input: RequestInfo, init?: RequestInit) => Promise<Response>;

export function getTransport(): Transport {
  return async (input: RequestInfo, init?: RequestInit): Promise<Response> => {
    const BASE = '/api/compute';
    const url = typeof input === 'string' ? `${BASE}${input.startsWith('/') ? input.slice(1) : input}` : `${BASE}${String(input).startsWith('/') ? String(input).slice(1) : String(input)}`;
    return fetch(url, init || {});
  };
}

export function setTransport(t: Transport) {
  // No-op base implementation; override via lib/transport.ts
}