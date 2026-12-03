'use client';

import { formatNumber } from '../../lib/format';

export type GageComponentKind = 'grr' | 'part' | 'ev' | 'av' | 'total';

export interface GageComponentsChartProps {
  spec: {
    components: Array<{
      name_tr: string;
      pct_sv: number;
      kind: GageComponentKind;
    }>;
  };
  height?: number;
  title?: string;
}

const KIND_COLORS: Record<GageComponentKind, string> = {
  grr: '#dc2626',
  ev: '#f97316',
  av: '#fbbf24',
  part: '#059669',
  total: '#6b7280',
};

const KIND_LABELS: Record<GageComponentKind, string> = {
  grr: 'Gage R&R',
  part: 'Parça',
  ev: 'Tekerrür (EV)',
  av: 'Tekrarlanabilirlik (AV)',
  total: 'Toplam',
};

export function GageComponentsChart({ spec, height = 360, title }: GageComponentsChartProps) {
  const { components } = spec;

  if (!components || components.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Bileşen grafiği için veri gerekli
      </div>
    );
  }

  const width = 800;
  const padding = { top: 55, right: 120, bottom: 45, left: 200 };
  const plotHeight = height - padding.top - padding.bottom;
  const plotWidth = width - padding.left - padding.right;

  const maxPct = Math.max(...components.map((c) => c.pct_sv), 100);
  const xMax = Math.ceil(maxPct / 10) * 10;
  const xTicks = [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].filter((t) => t <= xMax);

  const xScale = (value: number): number =>
    padding.left + (value / xMax) * plotWidth;

  const yPositions = components.map((_, i) =>
    padding.top + (i + 0.5) * (plotHeight / components.length),
  );

  const barHeight = Math.max(24, (plotHeight / components.length) * 0.7);

  const ariaLabel = [
    title ?? 'Gage R&R Varyans Bileşenleri',
    `${components.length} bileşen`,
  ].join(', ');

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">
          {title}
        </figcaption>
      ) : null}
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-auto w-full"
        role="img"
        aria-label={ariaLabel}
      >
        {/* Grid lines */}
        {xTicks.map((tick) => (
          <g key={`xgrid-${tick}`}>
            <line
              x1={xScale(tick)}
              y1={padding.top}
              x2={xScale(tick)}
              y2={height - padding.bottom}
              className="stroke-gray-100"
            />
            <text
              x={xScale(tick)}
              y={height - padding.bottom + 20}
              textAnchor="middle"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {tick}%
            </text>
          </g>
        ))}

        {/* %10 and %30 reference lines */}
        {10 <= xMax && (
          <line
            x1={xScale(10)}
            y1={padding.top}
            x2={xScale(10)}
            y2={height - padding.bottom}
            className="stroke-blue-500"
            strokeDasharray="6 4"
            strokeWidth="1.5"
          >
            <title>%10 kabul eşiği (iyi)</title>
          </line>
        )}
        {30 <= xMax && (
          <line
            x1={xScale(30)}
            y1={padding.top}
            x2={xScale(30)}
            y2={height - padding.bottom}
            className="stroke-amber-500"
            strokeDasharray="6 4"
            strokeWidth="1.5"
          >
            <title>%30 kabul eşiği (sınır)</title>
          </line>
        )}

        {/* Bars */}
        {components.map((component, index) => {
          const y = yPositions[index];
          const barY = y - barHeight / 2;
          const color = KIND_COLORS[component.kind];
          const barWidth = xScale(component.pct_sv) - padding.left;
          // 'total' bileşeni %100 referans çubuğu — baskın olmaması için opaklık düşürülür
          const fillOpacity = component.kind === 'total' ? 0.45 : 0.85;

          return (
            <g key={index}>
              <rect
                x={padding.left}
                y={barY}
                width={Math.max(0, barWidth)}
                height={barHeight}
                rx={4}
                className="stroke-white"
                strokeWidth="1"
                fill={color}
                fillOpacity={fillOpacity}
              >
                <title>
                  {KIND_LABELS[component.kind]} - {component.name_tr}: %SV = {formatNumber(component.pct_sv, 1)}%
                </title>
              </rect>
              {/* Value label at end of bar */}
              {barWidth > 50 && (
                <text
                  x={padding.left + barWidth - 8}
                  y={y + 4}
                  textAnchor="end"
                  className="fill-white text-[10px] font-medium tabular-nums"
                >
                  %{formatNumber(component.pct_sv, 1)}
                </text>
              )}
              {barWidth <= 50 && barWidth > 0 && (
                <text
                  x={padding.left + barWidth + 8}
                  y={y + 4}
                  textAnchor="start"
                  className="fill-gray-700 text-[10px] font-medium tabular-nums"
                >
                  %{formatNumber(component.pct_sv, 1)}
                </text>
              )}
            </g>
          );
        })}

        {/* Y-axis labels */}
        {components.map((component, index) => (
          <text
            key={`ylabel-${index}`}
            x={padding.left - 12}
            y={yPositions[index] + 4}
            textAnchor="end"
            className="fill-gray-700 text-[11px] font-medium"
          >
            {component.name_tr}
          </text>
        ))}

        {/* X-axis baseline */}
        <line
          x1={padding.left}
          y1={height - padding.bottom}
          x2={width - padding.right}
          y2={height - padding.bottom}
          className="stroke-gray-300"
        />

        {/* Legend for reference lines */}
        <g className="text-[10px]" aria-hidden="true">
          {10 <= xMax && (
            <g transform={`translate(${padding.left}, ${padding.top - 30})`}>
              <line x1="0" y1="0" x2="20" y2="0" className="stroke-blue-500" strokeDasharray="4 3" strokeWidth="1.5" />
              <text x="24" y="4" className="fill-blue-600">%10 iyi</text>
            </g>
          )}
          {30 <= xMax && (
            <g transform={`translate(${padding.left + 100}, ${padding.top - 30})`}>
              <line x1="0" y1="0" x2="20" y2="0" className="stroke-amber-500" strokeDasharray="4 3" strokeWidth="1.5" />
              <text x="24" y="4" className="fill-amber-600">%30 sınır</text>
            </g>
          )}
        </g>
      </svg>
    </figure>
  );
}