'use client';

import { useEffect } from 'react';
import { installPyodideTransport } from '@/lib/pyodide-bridge';

export function PyodideLoader() {
  useEffect(() => {
    let mounted = true;

    async function load() {
      try {
        await installPyodideTransport();
      } catch (e) {
        // Hata durumu EngineStatusBar tarafından işlenir
        console.error('Pyodide transport yüklenemedi:', e);
      }
    }

    if (mounted) {
      load();
    }

    return () => {
      mounted = false;
    };
  }, []);

  return null;
}