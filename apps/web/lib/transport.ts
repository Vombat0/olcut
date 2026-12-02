/* eslint-disable @typescript-eslint/no-explicit-any */

import { getTransport as baseGetTransport, setTransport as baseSetTransport } from './transport-base';

let transport: ((input: RequestInfo, init?: RequestInit) => Promise<Response>) = baseGetTransport();

// HF Static Space: hiçbir istek ham fetch'e düşmemeli — köprü kuyruğuna gir.
// (NEXT_PUBLIC_HF_STATIC yalnızca hf derlemesinde gömülür; SSR bunda etkilenmez.)
if (typeof window !== 'undefined' && process.env.NEXT_PUBLIC_HF_STATIC === '1') {
  transport = async (input, init) => {
    const bridge = await import('./pyodide-bridge');
    return bridge.bridgeRequest(input, init);
  };
}

export function setTransport(t: ((input: RequestInfo, init?: RequestInit) => Promise<Response>) | undefined) {
  if (t) {
    transport = t;
  }
}

// Allow override from window object (e.g., __OLCUT_TRANSPORT__ set by pyodide deployment)
if (typeof window !== 'undefined' && (window as any).__OLCUT_TRANSPORT__) {
  setTransport((window as any).__OLCUT_TRANSPORT__ as any);
}

export function getTransport(): ((input: RequestInfo, init?: RequestInit) => Promise<Response>) {
  return transport;
}