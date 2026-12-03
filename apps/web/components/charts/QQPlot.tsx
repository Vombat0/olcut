'use client';

import { formatNumber } from '../../lib/format';
import {
  makeScale,
  niceTicks,
  pathFromPoints,
  CHART_PADDING,
  CHART_WIDTH,
  CHART_HEIGHT,
  CHART_COLORS,
  CHART_FONT,
  renderYAxis,
  renderXBaseline,
  renderXTickLabels,
} from '../../lib/chart-utils.tsx';

export interface QQPlotProps {
  spec: { theoretical: number[]; sample: number[] };
  height?: number;
  title?: string;
}

export function QQPlot({ spec, height = CHART_HEIGHT, title }: QQPlotProps) {
  const { theoretical, sample } = spec;
  const n = Math.min(theoretical.length, sample.length);
  if (n === 0) {
    return <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">Q-Q grafiği için veri yok</div>;
  }

  const sortedTheory = [...theoretical].sort((a, b) => a - b).slice(0, n);
  const sortedSample = [...sample].sort((a, b) => a - b).slice(0, n);

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;

  const xMin = Math.min(...sortedTheory);
  const xMax = Math.max(...sortedTheory);
  const yMin = Math.min(...sortedSample);
  const yMax = Math.max(...sortedSample);
  const rangeX = xMax - xMin;
  const rangeY = yMax - yMin;
  const xScalePadding = rangeX * 0.1 || 1;
  const yScalePadding = rangeY * 0.1 || 1;
  const xMinScaled = xMin - xScalePadding;
  const xMaxScaled = xMax + xScalePadding;
  const yMinScaled = yMin - yScalePadding;
  const yMaxScaled = yMax + yScalePadding;

  const xScale = (v: number): number =>
    padding.left + ((v - xMinScaled) / (xMaxScaled - xMinScaled)) * (width - padding.left - padding.right);
  const yScale = (v: number): number =>
    padding.top + ((yMaxScaled - v) / (yMaxScaled - yMinScaled)) * (height - padding.top - padding.bottom);

  const xTicks = niceTicks(xMinScaled, xMaxScaled, 5);
  const yTicks = niceTicks(yMinScaled, yMaxScaled, 5);

  const points = sortedTheory.map((val, i) => ({
    x: val,
    y: sortedSample[i],
  }));

  // Reference line y=x from min to max of theoretical
  const refMin = Math.min(xMinScaled, yMinScaled);
  const refMax = Math.max(xMaxScaled, yMaxScaled);

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full" role="img">
        {/* Y-axis grid and ticks */}
        {yTicks.map((tick) => (
          <g key={`y-${tick}`}>
            <line
              x1={padding.left}
              y1={yScale(tick)}
              x2={plotRight}
              y2={yScale(tick)}
              stroke={CHART_COLORS.gridLine}
              strokeWidth={1}
            />
            <text
              x={padding.left - 8}
              y={yScale(tick) + 4}
              textAnchor="end"
              fill={CHART_COLORS.tickColor}
              fontSize={CHART_FONT.tickLabel}
              fontFamily="system-ui, -apple-system, sans-serif"
              style={{ fontVariantNumeric: 'tabular-nums' }}
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {/* X-axis grid and ticks */}
        {xTicks.map((tick) => (
          <g key={`x-${tick}`}>
            <line
              x1={xScale(tick)}
              y1={padding.top}
              x2={xScale(tick)}
              y2={plotBottom}
              stroke={CHART_COLORS.gridLine}
              strokeWidth={1}
            />
            <text
              x={xScale(tick)}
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

        {/* y=x reference line */}
        <line
          x1={xScale(refMin)}
          y1={yScale(refMin)}
          x2={xScale(refMax)}
          y2={yScale(refMax)}
          stroke={CHART_COLORS.qqReference}
          strokeWidth={1.5}
          strokeDasharray="4 4"
        >
          <title>Referans çizgisi (y=x)</title>
        </line>

        {/* Q-Q points */}
        {points.map((pt, i) => (
          <g key={i}>
            <circle
              cx={xScale(pt.x)}
              cy={yScale(pt.y)}
              r={3.5}
              fill={CHART_COLORS.qqPoint}
              fillOpacity={0.8}
              stroke={CHART_COLORS.white}
              strokeWidth={1}
            >
              <title>{`Teorik: ${formatNumber(pt.x)} — Gözlem: ${formatNumber(pt.y)}`}</title>
            </circle>
          </g>
        ))}
      </svg>
    </figure>
  );
}