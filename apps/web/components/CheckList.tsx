'use client';

import { formatNumber } from '../lib/format';

const LABEL_TR: Record<string, string> = {
  process_stability: 'Süreç Kararlılığı',
  outliers: 'Aykırı Değerler',
  capability_normality: 'Normallik (Yeterlilik)',
  constant_column: 'Sabit Sütun',
  missing_data: 'Eksik Veri',
  sample_size: 'Örneklem Büyüklüğü',
  subgroup_size: 'Alt Grup Büyüklüğü',
  normality: 'Normallik',
  equal_variance: 'Eşit Varyans',
  influential_points: 'Etkili Gözlemler',
  linearity: 'Doğrusallık',
  multicollinearity: 'Çoklu Doğrusallık',
  independence_note: 'Bağımsızlık',
  expected_frequency: 'Beklenen Frekans',
  duplicate_rows: 'Tekrar Eden Satırlar',
  // Regresyon varsayım kontrolleri (reg_*)
  reg_model_anlami: 'Model Anlamlılığı',
  reg_normallik: 'Artık Normalliği',
  reg_baguszluk: 'Gözlem Bağımsızlığı (Durbin-Watson)',
  reg_esit_varyans: 'Eşit Varyans (Breusch-Pagan)',
  reg_coklu_baginti: 'Çoklu Bağlantı (VIF)',
  reg_veri_hacmi: 'Veri Hacmi',
};

export interface CheckListItem {
  check: string;
  status: string;
  message_tr: string;
  remedy_tr?: string;
  evidence?: Record<string, unknown>;
}

export interface CheckListProps {
  // API dizi sözleşmesi sağlam; buna rağmen undefined'a karşı bileşen savunması var.
  checks?: CheckListItem[];
}

type NormalizedStatus = 'pass' | 'warn' | 'fail' | 'na';

const STATUS_ORDER: Record<NormalizedStatus, number> = {
  fail: 0,
  warn: 1,
  pass: 2,
  na: 3,
};

const STATUS_STYLES: Record<
  NormalizedStatus,
  { icon: string; iconClass: string; label: string }
> = {
  pass: { icon: '✓', iconClass: 'bg-green-100 text-green-700', label: 'Geçti' },
  warn: { icon: '!', iconClass: 'bg-amber-100 text-amber-700', label: 'Uyarı' },
  fail: { icon: '✕', iconClass: 'bg-red-100 text-red-700', label: 'Başarısız' },
  na: { icon: '—', iconClass: 'bg-gray-100 text-gray-600', label: 'Değerlendirilemedi' },
};

function normalizeStatus(status: string): NormalizedStatus {
  if (status === 'pass' || status === 'warn' || status === 'fail' || status === 'na') {
    return status;
  }
  return 'na';
}

function formatEvidenceValue(value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'number') return formatNumber(value);
  if (typeof value === 'boolean') return value ? 'Evet' : 'Hayır';
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) return value.map(formatEvidenceValue).join(', ');
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value, (_key, nestedValue) =>
        typeof nestedValue === 'number' ? formatNumber(nestedValue) : nestedValue,
      );
    } catch {
      return '—';
    }
  }
  return String(value);
}

export function CheckList({ checks = [] }: CheckListProps) {
  const sortedChecks = [...checks].sort(
    (left, right) =>
      STATUS_ORDER[normalizeStatus(left.status)] -
      STATUS_ORDER[normalizeStatus(right.status)],
  );
  const passedCount = checks.filter((check) => check.status === 'pass').length;

  return (
    <section className="rounded-lg border border-gray-200 bg-white shadow-sm">
      <header className="flex items-center justify-between gap-4 border-b border-gray-100 px-5 py-4">
        <h2 className="text-base font-semibold text-gray-900">Varsayım Kontrolleri</h2>
        <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium tabular-nums text-gray-700">
          {passedCount}/{checks.length} geçti
        </span>
      </header>

      {sortedChecks.length === 0 ? (
        <div
          className="mx-5 mb-5 rounded-lg border border-dashed border-gray-300 bg-gray-50 px-4 py-6 text-sm text-gray-500"
          role="note"
        >
          Bu analiz için varsayım kontrolü bulunmuyor.
        </div>
      ) : (
        <ul className="divide-y divide-gray-100">
          {sortedChecks.map((check, index) => {
            const status = normalizeStatus(check.status);
            const style = STATUS_STYLES[status];
            const evidenceEntries = Object.entries(check.evidence ?? {});

            return (
              <li key={`${check.check}-${index}`} className="px-5 py-4">
                <div className="flex items-start gap-3">
                  <span
                    className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-sm font-bold ${style.iconClass}`}
                    aria-label={style.label}
                  >
                    {style.icon}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-baseline gap-x-2">
                      <span className="text-xs font-medium uppercase tracking-wide text-gray-500">
                        {LABEL_TR[check.check] ?? check.check}
                      </span>
                      <span className="sr-only">{style.label}</span>
                    </div>
                    <p className="mt-1 text-sm leading-6 text-gray-800">
                      {check.message_tr}
                    </p>
                    {check.remedy_tr ? (
                      <p className="mt-1 text-sm leading-6 text-gray-500">
                        <span aria-hidden="true">→ </span>
                        {check.remedy_tr}
                      </p>
                    ) : null}

                    {evidenceEntries.length > 0 ? (
                      <details className="mt-2 text-xs text-gray-600">
                        <summary className="cursor-pointer font-medium text-gray-600 hover:text-gray-900">
                          Kanıtları göster
                        </summary>
                        <dl className="mt-2 grid gap-1 rounded-md bg-gray-50 p-3 sm:grid-cols-2">
                          {evidenceEntries.map(([key, value]) => (
                            <div key={key} className="flex min-w-0 justify-between gap-3">
                              <dt className="font-medium text-gray-600">{key}</dt>
                              <dd className="truncate text-right tabular-nums text-gray-800">
                                {formatEvidenceValue(value)}
                              </dd>
                            </div>
                          ))}
                        </dl>
                      </details>
                    ) : null}
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
