'use client';

import { formatNumber } from '../lib/format';

type TrustStatus = 'ok' | 'caution' | 'risk' | 'na';

type TrustCounts = {
  pass?: number;
  warn?: number;
  fail?: number;
  na?: number;
};

export interface TrustCardProps {
  // Bazı motorlar (ör. Pareto) boş rapor kartı ({}) gönderir — alanlar
  // sözleşmede opsiyonel; eksik/tanımsız değerler 'na' stiline düşer.
  reportCard: {
    status?: TrustStatus;
    score?: number;
    summary_tr?: string;
    counts?: Record<string, number>;
  };
  decision?: {
    decision_tr: string;
    icon?: string;
    color?: string;
    recommended_actions?: string[];
  } | null;
}

const STATUS_STYLES: Record<
  TrustStatus,
  { label: string; strip: string; border: string; accent: string; badge: string }
> = {
  ok: {
    label: 'Güvenilir',
    strip: 'bg-success',
    border: 'border-success',
    accent: 'accent-success',
    badge: 'border-green-200 bg-green-50 text-green-700',
  },
  caution: {
    label: 'Dikkat',
    strip: 'bg-warning',
    border: 'border-warning',
    accent: 'accent-warning',
    badge: 'border-amber-200 bg-amber-50 text-amber-700',
  },
  risk: {
    label: 'Riskli',
    strip: 'bg-danger',
    border: 'border-danger',
    accent: 'accent-danger',
    badge: 'border-red-200 bg-red-50 text-red-700',
  },
  na: {
    label: 'Değerlendirilemedi',
    strip: 'bg-gray-400',
    border: 'border-gray-400',
    accent: 'accent-gray-400',
    badge: 'border-gray-200 bg-gray-50 text-gray-700',
  },
};

const DECISION_STYLES: Record<string, string> = {
  green: 'border-green-300 bg-green-50 text-green-900',
  red: 'border-red-300 bg-red-50 text-red-900',
  yellow: 'border-amber-300 bg-amber-50 text-amber-900',
  amber: 'border-amber-300 bg-amber-50 text-amber-900',
  orange: 'border-orange-300 bg-orange-50 text-orange-900',
  blue: 'border-blue-300 bg-blue-50 text-blue-900',
  primary: 'border-blue-300 bg-blue-50 text-blue-900',
};

type CompatibleTrustCardProps = Omit<TrustCardProps, 'reportCard'> & {
  reportCard: Omit<TrustCardProps['reportCard'], 'counts'> & {
    counts?: TrustCounts;
  };
};

export function TrustCard({
  reportCard,
  decision,
}: TrustCardProps | CompatibleTrustCardProps) {
  // Savunma: eksik/tanımsız status (ör. 'green') 'na' stiline düşer.
  // Merkezî koruma view sayfasındaki boş report_card kontrolüdür.
  const status = STATUS_STYLES[reportCard.status ?? 'na'] ?? STATUS_STYLES.na;
  const score =
    typeof reportCard.score === 'number' && Number.isFinite(reportCard.score)
      ? Math.min(100, Math.max(0, reportCard.score))
      : 0;
  const counts = reportCard.counts ?? {};
  const decisionStyle =
    DECISION_STYLES[decision?.color?.toLowerCase() ?? ''] ??
    'border-primary/30 bg-blue-50 text-blue-900';

  return (
    <section
      className={`overflow-hidden rounded-lg border border-gray-200 border-l-4 bg-white shadow-sm ${status.border}`}
      aria-label="Güven Kartı"
    >
      <div className={`h-2 w-full ${status.strip}`} />

      <div className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold text-gray-900">Güven Kartı</h2>
              <span
                className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${status.badge}`}
              >
                {status.label}
              </span>
            </div>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-gray-700">
              {reportCard.summary_tr}
            </p>
          </div>

          <div className="min-w-36 text-right">
            <div className="text-3xl font-bold tabular-nums text-gray-900">
              {formatNumber(score, 0)}
            </div>
            <div className="text-xs text-gray-500">Skor</div>
            <progress
              value={score}
              max="100"
              className={`mt-2 h-1.5 w-full ${status.accent}`}
              aria-label={`Güven skoru: ${formatNumber(score, 0)} / 100`}
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2" aria-label="Kontrol sayımları">
          <span className="rounded-full border border-green-200 bg-green-50 px-2.5 py-1 text-xs font-medium tabular-nums text-green-700">
            ✓ {formatNumber(counts.pass ?? 0, 0)}
          </span>
          <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium tabular-nums text-amber-700">
            ! {formatNumber(counts.warn ?? 0, 0)}
          </span>
          <span className="rounded-full border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-medium tabular-nums text-red-700">
            ✕ {formatNumber(counts.fail ?? 0, 0)}
          </span>
          <span className="rounded-full border border-gray-200 bg-gray-50 px-2.5 py-1 text-xs font-medium tabular-nums text-gray-700">
            — {formatNumber(counts.na ?? 0, 0)}
          </span>
        </div>

        {decision ? (
          <div className={`mt-5 rounded-lg border p-4 ${decisionStyle}`}>
            <div className="flex items-start gap-3">
              <span className="text-2xl leading-none" aria-hidden="true">
                {decision.icon ?? '•'}
              </span>
              <div className="min-w-0">
                <p className="font-semibold">{decision.decision_tr}</p>
                {decision.recommended_actions?.length ? (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                    {decision.recommended_actions.map((action, index) => (
                      <li key={`${action}-${index}`}>{action}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </section>
  );
}
