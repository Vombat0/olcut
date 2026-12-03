'use client';

import { formatNumber } from '../../lib/format';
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
  renderXTickLabels,
  renderLegend,
  type LegendItem,
} from '../../lib/chart-utils.tsx';

export interface TrendChartSpec {
  points: Array<{ x: number; y: number }>;
  center_line?: number;
  trend_line?: { slope: number; intercept: number };
}

export interface TrendChartProps {
  spec: {
    points: Array<{ x: number; y: number }>;
    center_line?: number;
    trend_line?: { slope: number; intercept: number };
  };
  height?: number;
  title?: string;
}

export function TrendChart({ spec, height = CHART_HEIGHT, title }: TrendChartProps) {
  const { points, center_line, trend_line } = spec;
  const filteredPoints = points.filter(
    (p) => Number.isFinite(p.x) && Number.isFinite(p.y),
  );

  if (filteredPoints.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Trend grafiği için veri gerekli
      </div>
    );
  }

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;

  const xValues = filteredPoints.map((p) => p.x);
  const yValues = filteredPoints.map((p) => p.y);

  let xMin = Math.min(...xValues);
  let xMax = Math.max(...xValues);
  let yMin = Math.min(...yValues);
  let yMax = Math.max(...yValues);

  // Include center_line and trend_line in bounds
  if (center_line !== undefined && Number.isFinite(center_line)) {
    yMin = Math.min(yMin, center_line);
    yMax = Math.max(yMax, center_line);
  }
  if (trend_line !== undefined) {
    const trendYMin = trend_line.slope * xMin + trend_line.intercept;
    const trendYMax = trend_line.slope * xMax + trend_line.intercept;
    yMin = Math.min(yMin, trendYMin, trendYMax);
    yMax = Math.max(yMax, trendYMin, trendYMax);
  }

  const xRange = xMax - xMin || 1;
  const yRange = yMax - yMin || 1;
  xMin -= xRange * 0.1;
  xMax += xRange * 0.1;
  yMin -= yRange * 0.1;
  yMax += yRange * 0.1;

  if (xMin === xMax) {
    xMin -= 1;
    xMax += 1;
  }
  if (yMin === yMax) {
    yMin -= 1;
    yMax += 1;
  }

  const xTicks = niceTicks(xMin, xMax, 5);
  const yTicks = niceTicks(yMin, yMax, 5);

  const x = (value: number): number =>
    padding.left + ((value - xMin) / (xMax - xMin)) * (width - padding.left - padding.right);

  const y = (value: number): number =>
    padding.top + ((yMax - value) / (yMax - yMin)) * (height - padding.top - padding.bottom);

  const scale = { x, y, invertY: () => yMin };

  const trendPathPoints = trend_line
    ? [
        { x: xMin, y: trend_line.slope * xMin + trend_line.intercept },
        { x: xMax, y: trend_line.slope * xMax + trend_line.intercept },
      ]
    : [];

  const dataPoints = filteredPoints.map((p) => ({ x: x(p.x), y: y(p.y) }));
  const dataPath = pathFromPoints(dataPoints);

  const ariaLabel = [
    title ?? 'Trend grafiği',
    `${filteredPoints.length} nokta`,
    center_line !== undefined ? `merkez: ${formatNumber(center_line)}` : '',
    trend_line !== undefined ? `regresyon: slope=${formatNumber(trend_line.slope)}, intercept=${formatNumber(trend_line.intercept)}` : '',
  ]
    .filter(Boolean)
    .join(', ');

  // Legend items
  const legendItems: LegendItem[] = [
    { label: 'Veri', color: CHART_COLORS.series, type: 'line' },
  ];
  if (center_line !== undefined && Number.isFinite(center_line)) {
    legendItems.push({ label: `Merkez ${formatNumber(center_line)}`, color: CHART_COLORS.center, type: 'dash', dashArray: '4 4' });
  }
  if (trend_line !== undefined) {
    legendItems.push({ label: 'Trend', color: CHART_COLORS.trendLine, type: 'line' });
  }

  const xTickPoints = filteredPoints.map((p, idx) => ({
    position: idx,
    label: formatNumber(p.x),
  }));

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full" role="img" aria-label={ariaLabel}>
        {/* Y-axis grid and ticks */}
        {renderYAxis({
          scale: { x: () => 0, y, invertY: () => 0 },
          ticks: yTicks,
          padding,
          width,
          labelFormatter: (v) => formatNumber(v),
        })}

        {/* X-axis grid and ticks */}
        {xTicks.map((tick) => (
          <g key={`x-${tick}`}>
            <line
              x1={x(tick)}
              y1={padding.top}
              x2={x(tick)}
              y2={plotBottom}
              stroke={CHART_COLORS.gridLine}
              strokeWidth={1}
            />
            <text
              x={x(tick)}
              y={plotBottom + 18}
              textAnchor="middle"
              fill={CHART_COLORS.tickColor}
              fontSize={CHART_FONT.tickLabel}
              fontFamily="system-ui, -apple-system, sans-serif"
              style={{ fontVariantNumeric: 'tabular-nums' }}
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {/* X baseline */}
        {renderXBaseline({ padding, width, plotBottom })}

        {/* Trend line */}
        {trend_line !== undefined && trendPathPoints.length >= 2 ? (
          <path
            d={pathFromPoints(trendPathPoints.map((p) => ({ x: x(p.x), y: y(p.y) })))}
            stroke={CHART_COLORS.trendLine}
            strokeWidth={2}
            fill="none"
          >
            <title>{`Trend: slope=${formatNumber(trend_line.slope)}, intercept=${formatNumber(trend_line.intercept)}`}</title>
          </path>
        ) : null}

        {/* Center line with badge */}
        {center_line !== undefined && Number.isFinite(center_line) ? (
          <g>
            <line
              x1={padding.left}
              y1={y(center_line)}
              x2={plotRight}
              y2={y(center_line)}
              stroke={CHART_COLORS.center}
              strokeWidth={1.5}
              strokeDasharray="4 4"
            />
            <text
              x={plotRight - 4}
              y={y(center_line) - 4}
              textAnchor="end"
              fill={CHART_COLORS.center}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              Merkez {formatNumber(center_line)}
            </text>
          </g>
        ) : null}

        {/* Data line */}
        <path d={dataPath} fill="none" stroke={CHART_COLORS.series} strokeWidth={2} />

        {/* Data points */}
        {filteredPoints.map((point, index) => {
          const cx = x(point.x);
          const cy = y(point.y);
          return (
            <g key={index}>
              <circle
                cx={cx}
                cy={cy}
                r={3}
                fill={CHART_COLORS.series}
                stroke={CHART_COLORS.white}
                strokeWidth={1.5}
              >
                <title>{`${formatNumber(point.x)}, ${formatNumber(point.y)}`}</title>
              </circle>
            </g>
          );
        })}

        {/* X-axis tick labels */}
        {renderXTickLabels({
          scale: { x: (pos) => x(filteredPoints[pos]?.x ?? 0), y: () => 0, invertY: () => 0 },
          points: xTickPoints,
          padding,
          plotBottom,
          labelStep: Math.max(1, Math.ceil(filteredPoints.length / 10)),
        })}

        {/* Legend */}
        {legendItems.length > 0 && renderLegend(legendItems, padding.left + 20, 16, 140)}
      </svg>
    </figure>
  );
}