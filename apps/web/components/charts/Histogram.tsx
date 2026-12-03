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

export interface HistogramProps {
  spec: {
    bins: Array<{ x0: number; x1: number; count: number }>;
    spec_limits?: { usl?: number; lsl?: number; target?: number };
    normal_curve?: Array<{ x: number; y: number }>;
  };
  height?: number;
  title?: string;
}

export function Histogram({ spec, height = CHART_HEIGHT, title }: HistogramProps) {
  const bins = spec.bins.filter(
    (bin) =>
      Number.isFinite(bin.x0) &&
      Number.isFinite(bin.x1) &&
      Number.isFinite(bin.count) &&
      bin.count >= 0,
  );

  if (bins.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Histogram için veri gerekli
      </div>
    );
  }

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;
  const plotWidth = plotRight - padding.left;

  const usl = spec.spec_limits?.usl;
  const lsl = spec.spec_limits?.lsl;
  const xCandidates = bins.flatMap((bin) => [bin.x0, bin.x1]);
  if (usl !== undefined && Number.isFinite(usl)) xCandidates.push(usl);
  if (lsl !== undefined && Number.isFinite(lsl)) xCandidates.push(lsl);
  const xMinRaw = Math.min(...xCandidates);
  const xMaxRaw = Math.max(...xCandidates);
  const xMin = xMinRaw === xMaxRaw ? xMinRaw - 0.5 : xMinRaw;
  const xMax = xMinRaw === xMaxRaw ? xMaxRaw + 0.5 : xMaxRaw;

  const x = (value: number): number =>
    padding.left + ((value - xMin) / (xMax - xMin)) * plotWidth;

  const maxCount = Math.max(...bins.map((bin) => bin.count));
  const normalPoints = (spec.normal_curve ?? []).filter(
    (point) => Number.isFinite(point.x) && Number.isFinite(point.y),
  );
  const maxYRaw = Math.max(maxCount, ...normalPoints.map((point) => point.y), 1);
  const yTicks = niceTicks(0, maxYRaw, 6);
  const yMax = yTicks[yTicks.length - 1] ?? maxYRaw;
  const scale = makeScale({
    width,
    height,
    padding,
    xCount: bins.length,
    yMin: 0,
    yMax,
  });

  const labelStep = Math.max(1, Math.ceil(bins.length / 10));

  const ariaLabel = [
    title ?? 'Histogram',
    `${bins.length} aralık`,
    `en yüksek frekans ${formatNumber(maxCount)}`,
  ].join(', ');

  // Legend items
  const legendItems: LegendItem[] = [
    { label: 'Frekans', color: CHART_COLORS.seriesLight, type: 'bar' },
  ];
  if (normalPoints.length > 1) {
    legendItems.push({ label: 'Normal dağılım', color: CHART_COLORS.normalCurve, type: 'line' });
  }
  if (usl !== undefined && Number.isFinite(usl)) {
    legendItems.push({ label: 'USL', color: CHART_COLORS.usl, type: 'dash', dashArray: '6 4' });
  }
  if (lsl !== undefined && Number.isFinite(lsl)) {
    legendItems.push({ label: 'LSL', color: CHART_COLORS.lsl, type: 'dash', dashArray: '6 4' });
  }
  if (spec.spec_limits?.target !== undefined && Number.isFinite(spec.spec_limits.target)) {
    legendItems.push({ label: 'Hedef', color: CHART_COLORS.target, type: 'dash', dashArray: '2 4' });
  }

  const xTickPoints = bins.map((bin, index) => ({
    position: index + 0.5, // Center of bin for label positioning
    label: formatNumber(bin.x0),
  }));

  // Adjust x for labels to use bin edges
  const xLabelScale = (value: number) => padding.left + ((value - xMin) / (xMax - xMin)) * plotWidth;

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
        {/* Y-axis grid and ticks */}
        {renderYAxis({
          scale,
          ticks: yTicks,
          padding,
          width,
          labelFormatter: (v) => formatNumber(v),
        })}

        {/* X baseline */}
        {renderXBaseline({ padding, width, plotBottom })}

        {/* Histogram bars with 1px gap and rounded corners */}
        {bins.map((bin, index) => {
          const left = x(bin.x0);
          const right = x(bin.x1);
          const barWidth = Math.max(1, right - left - 1); // 1px gap between bars
          const barLeft = left + 0.5; // Center the gap
          const barHeight = plotBottom - scale.y(bin.count);

          return (
            <g key={`${bin.x0}-${bin.x1}`}>
              <rect
                x={barLeft}
                y={scale.y(bin.count)}
                width={barWidth}
                height={Math.max(0, barHeight)}
                rx={3}
                fill={CHART_COLORS.seriesLight}
                fillOpacity={0.85}
                stroke={CHART_COLORS.series}
                strokeWidth={0.5}
              >
                <title>{`${formatNumber(bin.x0)}–${formatNumber(bin.x1)}: ${formatNumber(bin.count)} gözlem`}</title>
              </rect>
            </g>
          );
        })}

        {/* Spec limits with labels */}
        {usl !== undefined && Number.isFinite(usl) ? (
          <g>
            <line
              x1={x(usl)}
              y1={padding.top}
              x2={x(usl)}
              y2={plotBottom}
              stroke={CHART_COLORS.usl}
              strokeWidth={1.5}
              strokeDasharray="6 4"
            >
              <title>{`USL: ${formatNumber(usl)}`}</title>
            </line>
            <text
              x={x(usl)}
              y={padding.top + 14}
              textAnchor="middle"
              fill={CHART_COLORS.usl}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              USL {formatNumber(usl)}
            </text>
          </g>
        ) : null}
        {lsl !== undefined && Number.isFinite(lsl) ? (
          <g>
            <line
              x1={x(lsl)}
              y1={padding.top}
              x2={x(lsl)}
              y2={plotBottom}
              stroke={CHART_COLORS.lsl}
              strokeWidth={1.5}
              strokeDasharray="6 4"
            >
              <title>{`LSL: ${formatNumber(lsl)}`}</title>
            </line>
            <text
              x={x(lsl)}
              y={padding.top + 14}
              textAnchor="middle"
              fill={CHART_COLORS.lsl}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              LSL {formatNumber(lsl)}
            </text>
          </g>
        ) : null}
        {spec.spec_limits?.target !== undefined && Number.isFinite(spec.spec_limits.target) ? (
          <g>
            <line
              x1={x(spec.spec_limits.target)}
              y1={padding.top}
              x2={x(spec.spec_limits.target)}
              y2={plotBottom}
              stroke={CHART_COLORS.target}
              strokeWidth={1.5}
              strokeDasharray="2 4"
            >
              <title>{`Hedef: ${formatNumber(spec.spec_limits.target)}`}</title>
            </line>
            <text
              x={x(spec.spec_limits.target)}
              y={padding.top + 14}
              textAnchor="middle"
              fill={CHART_COLORS.target}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              Hedef {formatNumber(spec.spec_limits.target)}
            </text>
          </g>
        ) : null}

        {/* Normal curve - smooth path */}
        {normalPoints.length > 1 ? (
          <path
            d={smoothPathFromPoints(
              normalPoints.map((point) => ({ x: x(point.x), y: scale.y(point.y) })),
              0.5
            )}
            fill="none"
            stroke={CHART_COLORS.normalCurve}
            strokeWidth={2}
          />
        ) : null}

        {/* X-axis tick labels at bin edges */}
        {bins.map((bin, index) => {
          if (index % labelStep !== 0 && index !== bins.length - 1) return null;
          return (
            <text
              key={`x-label-${index}`}
              x={xLabelScale(bin.x0)}
              y={plotBottom + 18}
              textAnchor="middle"
              fill={CHART_COLORS.tickColor}
              fontSize={CHART_FONT.tickLabel}
              fontFamily="system-ui, -apple-system, sans-serif"
              style={{ fontVariantNumeric: 'tabular-nums' }}
            >
              {formatNumber(bin.x0)}
            </text>
          );
        })}

        {/* Legend */}
        {legendItems.length > 0 && renderLegend(legendItems, padding.left + 20, 16, 120)}
      </svg>
    </figure>
  );
}