'use client';

import dynamic from 'next/dynamic';

// HF_STATIC modunda client-side engine status bar ve transport yükleyici
const EngineStatusBar = dynamic(() => import('@/components/EngineStatusBar').then((m) => m.EngineStatusBar), { ssr: false });
const PyodideLoader = dynamic(() => import('@/components/PyodideLoader').then((m) => m.PyodideLoader), { ssr: false });

export function HfStaticClientWrapper() {
  return (
    <>
      <PyodideLoader />
      <EngineStatusBar />
    </>
  );
}