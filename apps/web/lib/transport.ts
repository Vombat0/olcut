/* eslint-disable @typescript-eslint/no-explicit-any */

import { getTransport as baseGetTransport, setTransport as baseSetTransport } from './transport-base';

let transport: ((input: RequestInfo, init?: RequestInit) => Promise<Response>) = baseGetTransport();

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