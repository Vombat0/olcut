'use client';

import { formatNumber, formatPercent } from '../../lib/format';
import {
  makeScale,
  niceTicks,
  pathFromPoints,
  smoothPathFromPoints,
  CHART_PADDING,
  CHART_WIDTH,
  CHART_HEIGHT,
  CHART_COLORS,
  CHART_FONT,
  renderYAxis,
  renderXBaseline,
  renderLegend,
  type LegendItem,
} from '../../lib/chart-utils.tsx';

export interface ParetoChartProps {
  // Motor sözleşmesi (analyses/spc/pareto.py): bars azalan sırada;
  // cumulative_line aynı uzunlukta kümülatif yüzde; threshold_line vital few eşiği.
  spec: {
    bars: Array<{ category: string; count: number; percent?: number }>;
    cumulative_line?: Array<{ category: string; cum_percent: number }>;
    threshold_line?: number;
  };
  height?: number;
  title?: string;
}

export function ParetoChart({ spec, height = 380, title }: ParetoChartProps) {
  const threshold =
    typeof spec.threshold_line === 'number' && Number.isFinite(spec.threshold_line)
      ? spec.threshold_line
      : 80;
  const categories = spec.bars
    .map((bar, index) => ({
      name: bar.category,
      count: bar.count,
      cumulative_pct: spec.cumulative_line?.[index]?.cum_percent ?? 0,
    }))
    .filter((category) => Number.isFinite(category.count) && category.count >= 0)
    .sort((left, right) => right.count - left.count);

  if (categories.length === 0) {
    return (
      <div
        className="rounded-lg border border-dashed border-gray-300 bg-gray-50 p-6 text-sm text-gray-500"
        role="note"
      >
        Bu analiz için Pareto kategorisi bulunmuyor.
      </div>
    );
  }

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;
  const plotWidth = plotRight - padding.left;

  const maxCountRaw = Math.max(...categories.map((category) => category.count), 1);
  const countTicks = niceTicks(0, maxCountRaw, 6);
  const countMax = countTicks[countTicks.length - 1] ?? maxCountRaw;
  const countScale = makeScale({
    width,
    height,
    padding,
    xCount: categories.length,
    yMin: 0,
    yMax: countMax,
  });
  const percentScale = makeScale({
    width,
    height,
    padding,
    xCount: categories.length,
    yMin: 0,
    yMax: 100,
  });
  const total = categories.reduce((sum, category) => sum + category.count, 0);
  let runningTotal = 0;
  const cumulativePoints = categories.map((category, index) => {
    runningTotal += category.count;
    // total=0'da motor değerine düşülür; NaN/null gelirse 0'a sabitlenir.
    const cumulativePct =
      total > 0
        ? (runningTotal / total) * 100
        : Number.isFinite(category.cumulative_pct)
          ? category.cumulative_pct
          : 0;
    return {
      x: countScale.x(index),
      y: percentScale.y(cumulativePct),
      pct: cumulativePct,
    };
  });
  const barWidth = Math.max(
    4,
    (plotWidth / categories.length) * 0.7,
  );

  const ariaLabel = [
    title ?? 'Pareto grafiği',
    `${categories.length} kategori`,
    `toplam ${formatNumber(total)}`,
  ].join(', ');

  // Legend items - chip style
  const legendItems: LegendItem[] = [
    { label: 'Sıklık', color: CHART_COLORS.seriesLight, type: 'bar' },
    { label: 'Kümülatif %', color: CHART_COLORS.cumulative, type: 'line' },
    { label: `%${Math.round(threshold)} Eşiği`, color: CHART_COLORS.violation, type: 'dash', dashArray: '7 4' },
  ];

  const xTickPoints = categories.map((_, index) => ({
    position: index,
    label: '',
  }));

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4">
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
        {/* Y-axis grid and ticks (count axis - left) */}
        {renderYAxis({
          scale: countScale,
          ticks: countTicks,
          padding,
          width,
          labelFormatter: (v) => formatNumber(v),
        })}

        {/* Right Y-axis (% axis) - thin ticks */}
        {[0, 20, 40, 60, 80, 100].map((tick) => (
          <text
            key={`percent-${tick}`}
            x={plotRight + 8}
            y={percentScale.y(tick) + 4}
            fill={CHART_COLORS.tickColor}
            fontSize="10px"
            fontFamily="system-ui, -apple-system, sans-serif"
            style={{ fontVariantNumeric: 'tabular-nums' }}
          >
            {formatPercent(tick, 0)}
          </text>
        ))}

        {/* X baseline */}
        {renderXBaseline({ padding, width, plotBottom })}

        {/* Threshold line (vital few eşiği — motor parametresi) */}
        <line
          x1={padding.left}
          y1={percentScale.y(threshold)}
          x2={plotRight}
          y2={percentScale.y(threshold)}
          stroke={CHART_COLORS.violation}
          strokeWidth={1}
          strokeDasharray="7 4"
        />
        <text
          x={padding.left + 4}
          y={percentScale.y(threshold) - 5}
          fill={CHART_COLORS.violation}
          fontSize={CHART_FONT.badge}
          fontWeight={500}
          fontFamily="system-ui, -apple-system, sans-serif"
        >
          {`%${Math.round(threshold)} eşiği`}
        </text>

        {/* Bars with 1px gap and rounded corners */}
        {categories.map((category, index) => {
          const x = countScale.x(index);
          const y = countScale.y(category.count);
          const barLeft = x - barWidth / 2;
          const barHeight = plotBottom - y;

          return (
            <g key={`${category.name}-${index}`}>
              <rect
                x={barLeft}
                y={y}
                width={Math.max(1, barWidth - 1)} // 1px gap
                height={Math.max(0, barHeight)}
                rx={3}
                fill={CHART_COLORS.seriesLight}
                fillOpacity={0.85}
                stroke={CHART_COLORS.series}
                strokeWidth={0.5}
              >
                <title>{`${category.name}: ${formatNumber(category.count)}`}</title>
              </rect>
              <text
                x={x}
                y={Math.max(padding.top + 12, y - 4)}
                textAnchor="middle"
                fill={CHART_COLORS.tickColor}
                fontSize="9px"
                fontFamily="system-ui, -apple-system, sans-serif"
                style={{ fontVariantNumeric: 'tabular-nums' }}
              >
                {formatNumber(category.count, 0)}
              </text>
            </g>
          );
        })}

        {/* Cumulative line - smooth */}
        <path
          d={smoothPathFromPoints(cumulativePoints, 0.4)}
          fill="none"
          stroke={CHART_COLORS.cumulative}
          strokeWidth={2}
        >
          <title>Kümülatif yüzde</title>
        </path>
        {/* Cumulative points */}
        {cumulativePoints.map((point, index) => (
          <circle
            key={`cumulative-${index}`}
            cx={point.x}
            cy={point.y}
            r={3.5}
            fill={CHART_COLORS.cumulative}
            stroke={CHART_COLORS.white}
            strokeWidth={1.5}
          >
            <title>{`Kümülatif: ${formatPercent(point.pct)}`}</title>
          </circle>
        ))}

        {/* X-axis labels rotated */}
        {categories.map((category, index) => (
          <text
            key={`label-${category.name}-${index}`}
            x={countScale.x(index)}
            y={plotBottom + 14}
            textAnchor="end"
            transform={`rotate(-35, ${countScale.x(index)}, ${plotBottom + 14})`}
            fill={CHART_COLORS.tickColor}
            fontSize="9px"
            fontFamily="system-ui, -apple-system, sans-serif"
          >
            {category.name}
          </text>
        ))}

        {/* Legend - chip style, top right */}
        {renderLegend(legendItems, plotRight - 360, 16, 120)}
      </svg>
    </figure>
  );
}