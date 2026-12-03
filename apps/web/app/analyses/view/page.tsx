'use client';

import { use, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Suspense } from 'react';

import {
  AnalysisResult,
  Check,
  Graph,
  ReportCard,
  Table,
} from '@/lib/api';
import { getAnalysis } from '@/lib/api';
import { TrustCard } from '@/components/TrustCard';
import { CheckList } from '@/components/CheckList';
import { ChartRenderer } from '@/components/charts/ChartRenderer';
import { formatNumber, formatPercent } from '@/lib/format';
import { LABEL_TR } from '@/lib/labels';

export default function AnalysisViewPage() {
  // useSearchParams export/prerender için Suspense sınırı gerektirir
  return (
    <Suspense fallback={<div className="p-8 text-gray-500">Yükleniyor…</div>}>
      <AnalysisViewInner />
    </Suspense>
  );
}

function AnalysisViewInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const runId = searchParams.get('run');

  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function load() {
      if (!runId) {
        router.push('/');
        return;
      }
      try {
        const data = await getAnalysis(runId);
        if (cancelled) return;
        setResult(data);
      } catch (err) {
        if (cancelled) return;
        setError(
          err instanceof Error && (err as any).messageTr
            ? (err as any).messageTr
            : 'Sonuç yüklenemedi. Lütfen tekrar deneyin.'
        );
      } finally {
        if (cancelled) return;
        setIsLoading(false);
      }
    }

    load();

    return () => {
      cancelled = true;
    };
  }, [runId]);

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
          ← Ana sayfa
        </button>
      </div>
    );
  }

  if (isLoading || !result) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex flex-col items-center gap-2 animate-pulse">
          <div className="w-8 h-8 rounded-full bg-slate-200" />
          <div className="w-64 h-4 rounded bg-slate-200" />
        </div>
        <p className="mt-4 text-sm text-slate-500">Sonuç yükleniyor…</p>
      </div>
    );
  }

  const scalarMetrics = extractScalarMetrics(result);
  const controlChart = result.graphs.find((g: Graph) => g.type === 'control_chart');
  const otherGraphs = result.graphs.filter((g: Graph) => g.type !== 'control_chart');

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      {/* Breadcrumb */}
      <nav className="flex items-center gap-2 text-sm text-slate-500 mb-6" aria-label="breadcrumb">
        <span>Veri</span>
        <span className="text-slate-300">/</span>
        <span>Analiz</span>
        <span className="text-slate-300">/</span>
        <span>Sonuç</span>
        <span className="ml-2 text-slate-400">{shortRunId(result.run_id)}</span>
      </nav>

      {/* Trust Card — en üstte */}
      <section className="mb-8">
        <TrustCard reportCard={result.report_card} decision={result.decision} />
      </section>

      {/* İki sütun: grafikler sol, check list sağ */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-8 space-y-6">
          {controlChart && (
            <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-semibold text-slate-900 mb-3">
                {controlChart.title_tr}
              </h3>
              <ChartRenderer graph={controlChart} />
            </section>
          )}
          {otherGraphs.map((graph: Graph) => (
            <section
              key={graph.id}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <h3 className="text-base font-semibold text-slate-900 mb-3">
                {graph.title_tr ?? graph.id}
              </h3>
              <ChartRenderer graph={graph} />
            </section>
          ))}
          {result.graphs.length === 0 && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-12 text-center">
              <p className="text-slate-500">Grafik bulunamadı.</p>
            </div>
          )}

          {/* Analiz Tabloları — grafiklerin ALTINDA tam genişlik */}
          {result.tables && result.tables.length > 0 && (
            <section className="mt-8 space-y-6">
              <h3 className="text-base font-semibold text-slate-900">Analiz Tabloları</h3>
              {result.tables.map((table: Table) => (
                <TableView key={table.id} table={table} />
              ))}
            </section>
          )}
        </div>

        <div className="lg:col-span-4">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm sticky top-6">
            <h3 className="text-base font-semibold text-slate-900 mb-4">Kontrol Noktaları</h3>
            <CheckList checks={result.checks} />
          </section>

          {/* Skaler sonuç kartları (KPI) — en fazla 6, sıralı */}
          {scalarMetrics.length > 0 && (
            <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
              <h3 className="text-base font-semibold text-slate-900 mb-4">
                Özet Göstergeler
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {scalarMetrics.slice(0, 6).map((m) => (
                  <div
                    key={m.label}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-3"
                  >
                    <div className="text-xs text-slate-500 uppercase tracking-wide mb-1">
                      {m.label}
                    </div>
                    <div className="text-lg font-bold text-slate-900 tabular-nums">
                      {m.value}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>

      {/* Yeni analiz butonu */}
      <div className="mt-8">
        <button
          onClick={() => router.push('/')}
          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-blue-600 bg-blue-50 rounded hover:bg-blue-100 transition-colors focus-visible:ring-2 focus-visible:ring-blue-500"
        >
          ← Yeni analiz
        </button>
      </div>
    </div>
  );
}

/** Tablo görüntüleme bileşeni — modern stil, generik render */
function TableView({ table }: { table: Table }) {
  const { title_tr, columns, rows } = table;

  if (!rows || rows.length === 0) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h4 className="text-base font-semibold text-slate-900 mb-3">{title_tr}</h4>
        <p className="text-slate-500 text-sm">Tablo verisi boş.</p>
      </div>
    );
  }

  // Kolon sırası: columns varsa onu kullan (key → name fallback), yoksa ilk satırın key'leri
  const columnKeys = columns && columns.length > 0
    ? columns.map((c) => c.key ?? c.name ?? '')
    : Object.keys(rows[0]);

  const columnLabels = columns && columns.length > 0
    ? columns.map((c) => c.label_tr ?? c.label ?? c.key ?? c.name ?? '')
    : columnKeys;

  // Sütun meta verisi (type, format) — columns ile index eşleşir
  const columnMeta = columns && columns.length > 0
    ? columns.map((c) => ({ type: c.type, format: c.format }))
    : columnKeys.map(() => ({ type: undefined, format: undefined }));

  // Hücre değerini formatla: kolonun type/format'ına göre, null/NaN → "—"
  const formatCell = (value: unknown, meta: { type?: string; format?: string }): string => {
    if (value === null || value === undefined) return '—';
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) return '—';
      // type === 'number' veya format varsa formatNumber kullan
      if (meta.type === 'number' || meta.format) {
        const decimals = meta.format ? parseInt(meta.format.replace(/[^0-9]/g, ''), 10) : undefined;
        return formatNumber(value, decimals);
      }
      return formatNumber(value);
    }
    if (typeof value === 'boolean') return value ? 'Evet' : 'Hayır';
    if (Array.isArray(value)) return `[${value.map((v) => formatCell(v, {})).join(', ')}]`;
    if (typeof value === 'object') return JSON.stringify(value);
    return String(value);
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      <div className="p-4 border-b border-slate-200 bg-slate-50">
        <h4 className="text-base font-semibold text-slate-900">{title_tr}</h4>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm" role="table">
          <thead className="bg-slate-50">
            <tr>
              {columnLabels.map((label, idx) => (
                <th
                  key={columnKeys[idx] || idx}
                  className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-slate-600 border-b border-slate-200 whitespace-nowrap"
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((row, rowIdx) => (
              <tr
                key={rowIdx}
                className="hover:bg-slate-50 transition-colors"
              >
                {columnKeys.map((key, colIdx) => (
                  <td
                    key={colIdx}
                    className="px-3 py-2 text-slate-900 tabular-nums whitespace-normal break-words"
                  >
                    {formatCell(row[key], columnMeta[colIdx] ?? {})}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function extractScalarMetrics(result: AnalysisResult): Array<{
  label: string;
  value: string;
}> {
  const metrics: Array<{ label: string; value: string }> = [];
  const seenSpecLimits = new Set<string>();

  // 1. Önce result.scalars'dan Gage R&R ve diğer analizlerin scalar'larını al (öncelikli)
  // scalars: { key: { value, label_tr, format } }
  if (result.scalars && typeof result.scalars === 'object') {
    for (const [key, scalar] of Object.entries(result.scalars)) {
      if (scalar && typeof scalar === 'object' && 'value' in scalar) {
        const s = scalar as { value: number; label_tr?: string; format?: string };
        if (typeof s.value === 'number' && Number.isFinite(s.value)) {
          const label = s.label_tr ?? key;
          // format varsa kullan, yoksa formatNumber default (4 anlamlı basamak)
          const value = s.format ? formatNumber(s.value, parseInt(s.format.replace('%.', '').replace('.', '')) || 4) : formatNumber(s.value, 4);
          metrics.push({ label, value });
        }
      }
    }
  }

  // 2. Grafik spec'lerinden sayısal değerleri çıkar (merkez, UCL, LCL, sigma)
  for (const graph of result.graphs) {
    const spec = graph.spec as Record<string, unknown>;
    if (typeof spec.center === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — Merkez`,
        value: formatNumber(spec.center),
      });
    }
    if (typeof spec.ucl === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — UCL`,
        value: formatNumber(spec.ucl),
      });
    }
    if (typeof spec.lcl === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — LCL`,
        value: formatNumber(spec.lcl),
      });
    }
    if (typeof spec.sigma === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — σ`,
        value: formatNumber(spec.sigma),
      });
    }
    if (spec.spec_limits && typeof spec.spec_limits === 'object') {
      const sl = spec.spec_limits as { usl?: number; lsl?: number; target?: number };
      const specKey = JSON.stringify(sl);
      if (!seenSpecLimits.has(specKey)) {
        seenSpecLimits.add(specKey);
        if (typeof sl.usl === 'number') {
          metrics.push({ label: 'USL', value: formatNumber(sl.usl) });
        }
        if (typeof sl.lsl === 'number') {
          metrics.push({ label: 'LSL', value: formatNumber(sl.lsl) });
        }
        if (typeof sl.target === 'number') {
          metrics.push({ label: 'Hedef', value: formatNumber(sl.target) });
        }
      }
    }
  }

  // 3. Check'lerden p değerleri vb.
  for (const check of result.checks) {
    const ev = check.evidence as Record<string, unknown>;
    const label = LABEL_TR[check.check] ?? check.check;
    if (typeof ev.p === 'number') {
      metrics.push({
        label: `${label} — p`,
        value: formatPercent(ev.p),
      });
    }
    if (typeof ev.stat === 'number') {
      metrics.push({
        label: `${label} — istatistik`,
        value: formatNumber(ev.stat),
      });
    }
  }

  // Benzersizleştir (label bazlı) ve en fazla 6'sını al
  const seen = new Set<string>();
  const uniqueMetrics = metrics.filter((m) => {
    if (seen.has(m.label)) return false;
    seen.add(m.label);
    return true;
  });

  return uniqueMetrics.slice(0, 6);
}

function shortRunId(runId: string): string {
  return runId.length > 8 ? `…${runId.slice(-8)}` : runId;
}