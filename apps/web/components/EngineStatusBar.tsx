'use client';

import { useEffect, useState } from 'react';
import { subscribeEngineStatus, getEngineStatus } from '@/lib/pyodide-bridge';

export function EngineStatusBar() {
  const [status, setStatus] = useState(getEngineStatus());
  const [showRetry, setShowRetry] = useState(false);

  useEffect(() => {
    const unsubscribe = subscribeEngineStatus((s) => {
      setStatus(s);
      setShowRetry(s.phase === 'error');
    });
    return unsubscribe;
  }, []);

  if (status.phase === 'idle' || status.phase === 'ready') {
    return null;
  }

  const isError = status.phase === 'error';

  return (
    <div
      className={`fixed top-0 left-0 right-0 z-50 px-4 py-2 text-center text-sm font-medium transition-all duration-300 print:hidden ${
        isError ? 'bg-red-600 text-white' : 'bg-amber-600 text-white'
      }`}
      role="status"
      aria-live="polite"
    >
      {isError ? (
        <div className="flex items-center justify-center gap-2">
          <span>Motor yüklenemedi: {status.detail}</span>
          <button
            onClick={() => {
              window.location.reload();
            }}
            className="px-3 py-1 bg-white/20 hover:bg-white/30 rounded text-xs"
          >
            Yeniden Dene
          </button>
        </div>
      ) : (
        <span>Analiz motoru yükleniyor: {status.detail}…</span>
      )}
    </div>
  );
}