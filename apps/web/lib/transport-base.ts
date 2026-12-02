/* eslint-disable @typescript-eslint/no-explicit-any */

export type Transport = (input: RequestInfo, init?: RequestInit) => Promise<Response>;

export function getTransport(): Transport {
  return async (input: RequestInfo, init?: RequestInit): Promise<Response> => {
    // Çağıranlar path'i zaten BASE ('/api/compute') dahil veriyor —
    // burada BASE EKLEMEK çift önek yaratır (/api/compute/api/compute/...)
    return fetch(typeof input === 'string' ? input : String(input), init || {});
  };
}

export function setTransport(t: Transport) {
  // No-op base implementation; override via lib/transport.ts
}