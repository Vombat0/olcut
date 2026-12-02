'use client';

import { use, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Suspense } from 'react';

import {
  AnalysisCatalog,
  AnalysisRequest,
  AnalysisResult,
  ColumnInfo,
  DatasetUpload,
} from '@/lib/api';
import { AnalysisForm } from '@/components/AnalysisForm';
import { WorksheetPreview } from '@/components/WorksheetPreview';
import { getCatalog, getDataset, runAnalysis } from '@/lib/api';

export default function DatasetViewPage() {
  // useSearchParams export/prerender için Suspense sınırı gerektirir
  return (
    <Suspense fallback={<div className="p-8 text-gray-500">Yükleniyor…</div>}>
      <DatasetViewInner />
    </Suspense>
  );
}

function DatasetViewInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const datasetId = searchParams.get('dataset');

  const [dataset, setDataset] = useState<DatasetUpload | null>(null);
  const [catalog, setCatalog] = useState<AnalysisCatalog | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      if (!datasetId) {
        router.push('/');
        return;
      }
      try {
        const [ds, cat] = await Promise.all([getDataset(datasetId), getCatalog()]);
        if (cancelled) return;
        setDataset(ds);
        setCatalog(cat);
      } catch (err) {
        if (cancelled) return;
        setError(
          err instanceof Error && (err as any).messageTr
            ? (err as any).messageTr
            : 'Veri yüklenemedi. Lütfen tekrar deneyin.'
        );
      }
    }

    load();

    return () => {
      cancelled = true;
    };
  }, [datasetId]);

  const numericColumns: ColumnInfo[] = dataset?.columns.filter(
    (c: ColumnInfo) => c.dtype === 'numeric'
  ) ?? [];

  const handleRun = (req: AnalysisRequest) => {
    setIsRunning(true);
    setError(null);
    runAnalysis(req)
      .then((result: AnalysisResult) => {
        router.push(`/analyses/view/?run=${result.run_id}`);
      })
      .catch((err: any) => {
        setIsRunning(false);
        setError(
          err instanceof Error && (err as any).messageTr
            ? (err as any).messageTr
            : 'Analiz çalıştırılamadı. Lütfen tekrar deneyin.'
        );
      });
  };

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="error-box" role="alert" aria-live="assertive">
          {error}
        </div>
        <button
          onClick={() => router.push('/')}
          className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-blue-600 hover:underline"
        >
          ← Geri dön
        </button>
      </div>
    );
  }

  if (!dataset || !catalog) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex flex-col items-center gap-2 animate-pulse">
          <div className="w-8 h-8 rounded-full bg-slate-200" />
          <div className="w-48 h-4 rounded bg-slate-200" />
        </div>
        <p className="mt-4 text-sm text-slate-500">Veri yükleniyor…</p>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <nav className="flex items-center gap-2 text-sm text-slate-500 mb-6" aria-label="breadcrumb">
        <span>Veri</span>
        <span className="text-slate-300">/</span>
        <span>{dataset.source_name}</span>
      </nav>

      <h1 className="text-2xl font-bold text-slate-900 mb-1">
        {dataset.source_name}
      </h1>
      <p className="text-sm text-slate-600 mb-6">
        {dataset.row_count} satır × {dataset.column_count} kolon
      </p>

      {dataset.warnings.length > 0 && (
        <div className="warn-box mb-6" role="alert" aria-live="polite">
          {dataset.warnings.join(' ')}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Sol: veri özeti + kolon listesi + ön izleme */}
        <div className="lg:col-span-7 space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">Kolonlar</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm number-table">
                <thead>
                  <tr className="border-b border-slate-200">
                    <th className="pb-2 font-medium text-slate-600">Ad</th>
                    <th className="pb-2 font-medium text-slate-600">Tip</th>
                    <th className="pb-2 font-medium text-slate-600 tabular-nums">Eksik</th>
                    <th className="pb-2 font-medium text-slate-600 tabular-nums">Benzersiz</th>
                    <th className="pb-2 font-medium text-slate-600 tabular-nums">Güven</th>
                  </tr>
                </thead>
                <tbody>
                  {dataset.columns.map((col: ColumnInfo) => (
                    <tr key={col.name} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="py-2 text-slate-900 font-medium">{col.name}</td>
                      <td className="py-2">
                        <span
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                            col.dtype === 'numeric'
                              ? 'bg-blue-100 text-blue-700'
                              : col.dtype === 'categorical'
                              ? 'bg-purple-100 text-purple-700'
                              : col.dtype === 'datetime'
                              ? 'bg-indigo-100 text-indigo-700'
                              : col.dtype === 'boolean'
                              ? 'bg-pink-100 text-pink-700'
                              : 'bg-slate-100 text-slate-600'
                          }`}
                        >
                          {col.dtype}
                        </span>
                      </td>
                      <td className="py-2 tabular-nums text-slate-600">
                        {col.missing_count}
                      </td>
                      <td className="py-2 tabular-nums text-slate-600">
                        {col.unique_count}
                      </td>
                      <td className="py-2 tabular-nums text-slate-600">
                        {(col.confidence * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold text-slate-900 mb-4">İlk 20 Satır</h2>
            <WorksheetPreview rows={dataset.preview.rows} />
          </section>
        </div>

        {/* Sağ: analiz formu */}
        <div className="lg:col-span-5">
          <AnalysisForm
            datasetId={dataset.dataset_id}
            catalog={catalog}
            columns={dataset.columns}
            onRun={handleRun}
            isRunning={isRunning}
            error={null}
          />
        </div>
      </div>
    </div>
  );
}