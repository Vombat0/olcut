'use client';

import { formatNumber } from '../../lib/format';
import {
  CHART_COLORS,
  CHART_FONT,
  CHART_HEIGHT,
  CHART_PADDING,
  CHART_WIDTH,
  createSpecBadge,
  makeScale,
  niceTicks,
  renderLegend,
  renderXBaseline,
  renderXTickLabels,
  renderYAxis,
  type LegendItem,
} from '../../lib/chart-utils';

export interface ResidualFittedChartProps {
  spec: {
    fitted: Array<{ x: number; y: number }>;
    ref_line?: number;
  };
  height?: number;
  title?: string;
}

/** Artık vs Uygun Değer saçılımı — motor: basic/regression.py residual_fitted. */
export function ResidualFittedChart({
  spec,
  height = CHART_HEIGHT,
  title,
}: ResidualFittedChartProps) {
  // ref_line guard'da zorunlu tutulmaz; eksik/geçersizse render 0'a düşer.
  const refLine = typeof spec.ref_line === 'number' ? spec.ref_line : 0;
  // Rozet/lejant için kompakt gösterim — formatNumber(0) '0,0000' verir.
  const refLineLabel = formatNumber(refLine, 0);
  const points = (spec.fitted ?? []).filter(
    (point) => Number.isFinite(point.x) && Number.isFinite(point.y),
  );

  if (points.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Artık grafiği için veri yok
      </div>
    );
  }

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;

  // Y ölçeği simetrik (± mutlak maksimum artık): sıfır çizgisi hep ortada kalır.
  const yAbsMax = Math.max(...points.map((point) => Math.abs(point.y)), Math.abs(refLine));
  const yTicks = niceTicks(-yAbsMax, yAbsMax, 5);
  const yMin = yTicks[0] ?? -yAbsMax;
  const yMax = yTicks[yTicks.length - 1] ?? yAbsMax;

  const scale = makeScale({
    width,
    height,
    padding,
    xCount: Math.max(2, points.length),
    yMin,
    yMax,
  });
  const y = scale.y;

  // X: uygun değerler (sürekli) — %10 pay + nice tick domenine oturt.
  const xRawMin = Math.min(...points.map((point) => point.x));
  const xRawMax = Math.max(...points.map((point) => point.x));
  const xPad = (xRawMax - xRawMin) * 0.1 || 1;
  const xTicks = niceTicks(xRawMin - xPad, xRawMax + xPad, 5);
  const xMin = xTicks[0] ?? xRawMin - xPad;
  const xMax = xTicks[xTicks.length - 1] ?? xRawMax + xPad;

  const x = (value: number): number =>
    padding.left +
    ((value - xMin) / (xMax - xMin)) * (width - padding.left - padding.right);

  const legendItems: LegendItem[] = [
    { label: 'Artık', color: CHART_COLORS.series, type: 'dot' },
    {
      label: `Sıfır çizgisi (${refLineLabel})`,
      color: CHART_COLORS.violation,
      type: 'dash',
      dashArray: '5 4',
    },
  ];

  const ariaLabel = [
    title ?? 'Artık - uygun değer grafiği',
    `${points.length} nokta`,
    `referans ${refLineLabel}`,
  ].join(', ');

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-auto w-full"
        role="img"
        aria-label={ariaLabel}
      >
        {/* Y-ekseni ızgarası ve etiketleri */}
        {renderYAxis({
          scale: { x, y, invertY: scale.invertY },
          ticks: yTicks,
          padding,
          width,
          labelFormatter: (value) => formatNumber(value),
        })}

        {/* X-ekseni dikey ızgaraları */}
        {xTicks.map((tick) => (
          <line
            key={`x-grid-${tick}`}
            x1={x(tick)}
            y1={padding.top}
            x2={x(tick)}
            y2={plotBottom}
            stroke={CHART_COLORS.gridLine}
            strokeWidth={1}
          />
        ))}

        {/* X taban çizgisi + etiketler */}
        {renderXBaseline({ padding, width, plotBottom })}
        {renderXTickLabels({
          scale: { x, y: () => 0, invertY: () => 0 },
          points: xTicks.map((tick) => ({ position: tick, label: formatNumber(tick) })),
          padding,
          plotBottom,
        })}

        {/* Eksen başlıkları */}
        <text
          x={(padding.left + plotRight) / 2}
          y={plotBottom + 38}
          textAnchor="middle"
          fill={CHART_COLORS.labelColor}
          fontSize={CHART_FONT.axisLabel}
          fontFamily="system-ui, -apple-system, sans-serif"
        >
          Uygun Değer
        </text>
        <text
          transform={`rotate(-90 16 ${(padding.top + plotBottom) / 2})`}
          x={16}
          y={(padding.top + plotBottom) / 2}
          textAnchor="middle"
          fill={CHART_COLORS.labelColor}
          fontSize={CHART_FONT.axisLabel}
          fontFamily="system-ui, -apple-system, sans-serif"
        >
          Artık
        </text>

        {/* Sıfır referans çizgisi + sağda rozet */}
        {refLine >= yMin && refLine <= yMax ? (
          <g>
            <line
              x1={padding.left}
              y1={y(refLine)}
              x2={plotRight}
              y2={y(refLine)}
              stroke={CHART_COLORS.violation}
              strokeWidth={1}
              strokeDasharray="5 4"
            >
              <title>{`Referans çizgisi (${refLineLabel})`}</title>
            </line>
            {createSpecBadge(
              plotRight - 28,
              y(refLine),
              refLineLabel,
              CHART_COLORS.violation,
            )}
          </g>
        ) : null}

        {/* Artık noktaları */}
        {points.map((point, index) => (
          <circle
            key={`${point.x}-${point.y}-${index}`}
            cx={x(point.x)}
            cy={y(point.y)}
            r={3}
            fill={CHART_COLORS.series}
            fillOpacity={0.8}
            stroke={CHART_COLORS.white}
            strokeWidth={1}
          >
            <title>{`(${formatNumber(point.x)}, ${formatNumber(point.y)})`}</title>
          </circle>
        ))}

        {/* Lejant */}
        {renderLegend(legendItems, padding.left + 20, 16, 140)}
      </svg>
    </figure>
  );
}
