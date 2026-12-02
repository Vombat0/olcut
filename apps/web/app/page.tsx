'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { DataSourcePanel } from '@/components/DataSourcePanel';
import { uploadDataset } from '@/lib/api';

export default function HomePage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  async function handleFileSelected(file: File) {
    setError(null);
    try {
      const dataset = await uploadDataset(file);
      router.push(`/datasets/view/?dataset=${dataset.dataset_id}`);
    } catch (err) {
      if (err instanceof Error && (err as any).messageTr) {
        setError((err as any).messageTr);
      } else {
        setError('Dosya yüklenemedi. Lütfen tekrar deneyin.');
      }
    }
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl">
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Ölçüm verinizi yükleyin</h2>
      <p className="text-lg text-slate-600 mb-8">
        Süreç kararlılığını ve yeterliliğini saniyeler içinde görün.
      </p>

      <DataSourcePanel onFileSelected={handleFileSelected} />

      {error && (
        <div className="mt-6 error-box" role="alert" aria-live="assertive">
          {error}
        </div>
      )}
    </div>
  );
}
