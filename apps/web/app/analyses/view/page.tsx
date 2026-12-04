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
import { formatMetric, formatPercent } from '@/lib/format';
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
  // Rapor başlığındaki "Oluşturulma" zamanı — render'lar arasında sabit kalsın
  const [generatedAt] = useState(() => new Date());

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
      {/* Print-only kurumsal rapor başlığı — ekranda gizli, yazdırmada görünür */}
      <ReportHeader result={result} generatedAt={generatedAt} />

      {/* Yazdır butonu — ekran görünür, yazdırmada gizli */}
      <div className="flex justify-end mb-4 print:hidden">
        <button
          onClick={() => window.print()}
          className="inline-flex items-center gap-2 px-3 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded hover:bg-slate-50 transition-colors focus-visible:ring-2 focus-visible:ring-blue-500"
          aria-label="Raporu yazdır veya PDF olarak kaydet"
        >
          <span aria-hidden="true">⎙</span> Rapor / Yazdır
        </button>
      </div>

      {/* Breadcrumb */}
      <nav className="flex items-center gap-2 text-sm text-slate-500 mb-6 print:hidden" aria-label="breadcrumb">
        <span>Veri</span>
        <span className="text-slate-300">/</span>
        <span>Analiz</span>
        <span className="text-slate-300">/</span>
        <span>Sonuç</span>
        <span className="ml-2 text-slate-400">{shortRunId(result.run_id)}</span>
      </nav>

      {/* Trust Card — en üstte. Bazı motorlar (ör. Pareto) boş rapor kartı
          gönderir; bu durumda bölüm tamamen render edilmez (merkezî koruma,
          TrustCard kendi içinde de 'na' stiline düşerek savunur). */}
      {result.report_card && Object.keys(result.report_card).length > 0 ? (
        <section className="mb-8">
          <TrustCard reportCard={result.report_card} decision={result.decision} />
        </section>
      ) : null}

      {/* İki sütun: grafikler sol, check list sağ */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 print:block">
        <div className="lg:col-span-8 space-y-6 print:w-full">
          {controlChart && (
            <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm print:break-inside-avoid print:shadow-none">
              <h3 className="text-base font-semibold text-slate-900 mb-3">
                {controlChart.title_tr}
              </h3>
              <ChartRenderer graph={controlChart} />
            </section>
          )}
          {otherGraphs.map((graph: Graph) => (
            <section
              key={graph.id}
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm print:break-inside-avoid print:shadow-none"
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
            <section className="mt-8 space-y-6 print:break-inside-avoid">
              <h3 className="text-base font-semibold text-slate-900">Analiz Tabloları</h3>
              {result.tables.map((table: Table) => (
                <TableView key={table.id} table={table} />
              ))}
            </section>
          )}
        </div>

        <div className="lg:col-span-4 print:w-full">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm sticky top-6 print:static print:break-inside-avoid print:shadow-none">
            <h3 className="text-base font-semibold text-slate-900 mb-4">Kontrol Noktaları</h3>
            {result.checks && result.checks.length > 0 ? (
              <CheckList checks={result.checks} />
            ) : (
              <div
                className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-sm text-slate-500"
                role="note"
              >
                Bu analiz için varsayım kontrolü bulunmuyor.
              </div>
            )}
          </section>

          {/* Skaler sonuç kartları (KPI) — en fazla 6, sıralı */}
          {scalarMetrics.length > 0 && (
            <section className="mt-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm print:break-inside-avoid print:shadow-none">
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
      <div className="mt-8 print:hidden">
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
      // Tam sayılar ondalıksız TR biçimi (30,0000 → 30); diğerleri kolon
      // type/format'ına göre formatNumber davranışında kalır.
      if (meta.type === 'number' || meta.format) {
        const decimals = meta.format ? parseInt(meta.format.replace(/[^0-9]/g, ''), 10) : undefined;
        return formatMetric(value, decimals);
      }
      return formatMetric(value);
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

// Analize özel KPI önceliği — scalars'ın ilk 6 kartında anlamlı metrikler
// görünsün (aksi halde nesne ekleme sırası yönünden ilk 6'sı kullanılırdı).
const SCALAR_PRIORITY: Record<string, string[]> = {
  regression: ['r2', 'r2_adj', 's', 'f_statistic', 'durbin_watson', 'max_vif'],
};

function extractScalarMetrics(result: AnalysisResult): Array<{
  label: string;
  value: string;
}> {
  const metrics: Array<{ label: string; value: string }> = [];
  const seenSpecLimits = new Set<string>();

  // 1. Önce result.scalars'dan Gage R&R ve diğer analizlerin scalar'larını al (öncelikli)
  // scalars: { key: { value, label_tr, format } }
  if (result.scalars && typeof result.scalars === 'object') {
    const priority = SCALAR_PRIORITY[result.analysis_id];
    const entries = Object.entries(result.scalars);
    // Öncelik listesindeki anahtarlar başa alınır; kalanlar nesne sırasıyla eklenir.
    const ordered = priority
      ? [
          ...priority.flatMap((key) =>
            result.scalars[key] ? [[key, result.scalars[key]] as const] : [],
          ),
          ...entries.filter(([key]) => !priority.includes(key)),
        ]
      : entries;
    for (const [key, scalar] of ordered) {
      if (scalar && typeof scalar === 'object' && 'value' in scalar) {
        const s = scalar as { value: number; label_tr?: string; format?: string };
        if (typeof s.value === 'number' && Number.isFinite(s.value)) {
          const label = s.label_tr ?? key;
          // format varsa kullan, yoksa 4 basamak; tam sayılar ondalıksız
          // (formatMetric: İNDEKS 1,0000 → 1, ALT GRUP SAYISI 30,0000 → 30).
          const value = s.format ? formatMetric(s.value, parseInt(s.format.replace('%.', '').replace('.', '')) || 4) : formatMetric(s.value, 4);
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
        value: formatMetric(spec.center),
      });
    }
    if (typeof spec.ucl === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — UCL`,
        value: formatMetric(spec.ucl),
      });
    }
    if (typeof spec.lcl === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — LCL`,
        value: formatMetric(spec.lcl),
      });
    }
    if (typeof spec.sigma === 'number') {
      metrics.push({
        label: `${graph.title_tr ?? graph.id} — σ`,
        value: formatMetric(spec.sigma),
      });
    }
    if (spec.spec_limits && typeof spec.spec_limits === 'object') {
      const sl = spec.spec_limits as { usl?: number; lsl?: number; target?: number };
      const specKey = JSON.stringify(sl);
      if (!seenSpecLimits.has(specKey)) {
        seenSpecLimits.add(specKey);
        if (typeof sl.usl === 'number') {
          metrics.push({ label: 'USL', value: formatMetric(sl.usl) });
        }
        if (typeof sl.lsl === 'number') {
          metrics.push({ label: 'LSL', value: formatMetric(sl.lsl) });
        }
        if (typeof sl.target === 'number') {
          metrics.push({ label: 'Hedef', value: formatMetric(sl.target) });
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
        value: formatMetric(ev.stat),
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

const TR_DATE = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
});
const TR_DATETIME = new Intl.DateTimeFormat('tr-TR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});

function formatTrDate(value: string | undefined, withTime = false): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return (withTime ? TR_DATETIME : TR_DATE).format(date);
}

/** Print-only kurumsal rapor başlığı — ekranda gizli, yazdırmada görünür */
function ReportHeader({
  result,
  generatedAt,
}: {
  result: AnalysisResult;
  generatedAt: Date;
}) {
  const analysisName = LABEL_TR[result.analysis_id] ?? result.analysis_id;

  return (
    <div className="hidden print:block mb-6 pb-3 border-b-2 border-slate-900">
      <h1 className="text-xl font-bold text-slate-900">
        ÖLÇÜT — Kalite Analiz Raporu
      </h1>
      <div className="mt-2 grid grid-cols-2 gap-x-8 gap-y-1 text-xs text-slate-700">
        <div>
          <span className="font-semibold">Analiz:</span> {analysisName}
        </div>
        <div>
          <span className="font-semibold">Çalışma:</span>{' '}
          <span className="tabular-nums">{formatTrDate(result.executed_at)}</span>
        </div>
        <div>
          <span className="font-semibold">Run ID:</span>{' '}
          <span className="tabular-nums">{shortRunId(result.run_id)}</span>
        </div>
        <div>
          <span className="font-semibold">Oluşturulma:</span>{' '}
          <span className="tabular-nums">
            {TR_DATETIME.format(generatedAt)}
          </span>
        </div>
      </div>
    </div>
  );
}