'use client';

import { formatNumber } from '../../lib/format';
import {
  makeScale,
  niceTicks,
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

export interface BoxPlotGroupSpec {
  name: string;
  q1: number;
  median: number;
  q3: number;
  whisker_low: number;
  whisker_high: number;
  outliers?: number[];
}

export interface BoxPlotSpec {
  groups: Array<{
    name: string;
    q1: number;
    median: number;
    q3: number;
    whisker_low: number;
    whisker_high: number;
    outliers?: number[];
  }>;
}

export interface BoxPlotChartProps {
  spec: {
    groups: Array<{
      name: string;
      q1: number;
      median: number;
      q3: number;
      whisker_low: number;
      whisker_high: number;
      outliers?: number[];
    }>;
  };
  height?: number;
  title?: string;
}

export function BoxPlotChart({ spec, height = CHART_HEIGHT, title }: BoxPlotChartProps) {
  const { groups } = spec;

  if (groups.length === 0) {
    return <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">Kutup grafiği için veri gerekli</div>;
  }

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;

  const allWhiskerValues = groups.flatMap((g) => [g.whisker_low, g.whisker_high]);
  const allOutlierValues = groups.flatMap((g) => g.outliers ?? []);
  const allValues = [...allWhiskerValues, ...allOutlierValues];

  let yMin = Math.min(...allValues);
  let yMax = Math.max(...allValues);

  const yRange = yMax - yMin || 1;
  yMin -= yRange * 0.1;
  yMax += yRange * 0.1;

  if (yMin === yMax) {
    yMin -= 1;
    yMax += 1;
  }

  const yTicks = niceTicks(yMin, yMax, 5);

  const yScale = (value: number): number =>
    padding.top + ((yMax - value) / (yMax - yMin)) * (height - padding.top - padding.bottom);

  const groupXPositions = groups.map((_, i) =>
    padding.left + ((i + 0.5) / groups.length) * (width - padding.left - padding.right)
  );

  const ariaLabel = [
    title ?? 'Kutup grafiği',
    `${groups.length} grup`,
  ].join(', ');

  // Legend items
  const legendItems: LegendItem[] = [
    { label: 'Q1-Q3 (Kutu)', color: CHART_COLORS.boxFill, type: 'bar' },
    { label: 'Medyan', color: CHART_COLORS.medianLine, type: 'line' },
    { label: 'Uç Değerler', color: CHART_COLORS.outlier, type: 'dot' },
  ];

  const xTickPoints = groups.map((group, index) => ({
    position: index,
    label: group.name,
  }));

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full" role="img" aria-label={ariaLabel}>
        {/* Y-axis grid and ticks */}
        {renderYAxis({
          scale: { x: () => 0, y: yScale, invertY: () => 0 },
          ticks: yTicks,
          padding,
          width,
          labelFormatter: (v) => formatNumber(v),
        })}

        {/* X baseline */}
        {renderXBaseline({ padding, width, plotBottom })}

        {/* Box plots */}
        {groups.map((group, groupIndex) => {
          const x = groupXPositions[groupIndex];
          const q1y = yScale(group.q1);
          const q3y = yScale(group.q3);
          const mediany = yScale(group.median);
          const whisker_lowy = yScale(group.whisker_low);
          const whisker_highy = yScale(group.whisker_high);

          const boxWidth = Math.max(1, (width - padding.left - padding.right) / groups.length - 8);
          const boxLeft = x - boxWidth / 2;

          return (
            <g key={groupIndex}>
              {/* Whiskers */}
              <line
                x1={x}
                y1={whisker_lowy}
                x2={x}
                y2={whisker_highy}
                stroke={CHART_COLORS.whisker}
                strokeWidth={1.5}
              >
                <title>{`${group.name}: Uç değerler ${formatNumber(group.whisker_low)}–${formatNumber(group.whisker_high)}`}</title>
              </line>
              {/* Whisker caps */}
              <line
                x1={x - boxWidth / 4}
                y1={whisker_lowy}
                x2={x + boxWidth / 4}
                y2={whisker_lowy}
                stroke={CHART_COLORS.whisker}
                strokeWidth={1.5}
              />
              <line
                x1={x - boxWidth / 4}
                y1={whisker_highy}
                x2={x + boxWidth / 4}
                y2={whisker_highy}
                stroke={CHART_COLORS.whisker}
                strokeWidth={1.5}
              />

              {/* Box */}
              <rect
                x={boxLeft}
                y={Math.min(q1y, q3y)}
                width={boxWidth}
                height={Math.abs(q3y - q1y)}
                rx={3}
                fill={CHART_COLORS.boxFill}
                fillOpacity={0.3}
                stroke={CHART_COLORS.boxStroke}
                strokeWidth={1.5}
              >
                <title>{`${group.name}: Q1=${formatNumber(group.q1)}, Medyan=${formatNumber(group.median)}, Q3=${formatNumber(group.q3)}`}</title>
              </rect>

              {/* Median line */}
              <line
                x1={x - boxWidth / 3}
                x2={x + boxWidth / 3}
                y1={mediany}
                y2={mediany}
                stroke={CHART_COLORS.medianLine}
                strokeWidth={2.5}
              >
                <title>{`${group.name}: Medyan ${formatNumber(group.median)}`}</title>
              </line>

              {/* Outliers */}
              {group.outliers?.map((outlier, oIndex) => (
                <circle
                  key={`${groupIndex}-${oIndex}`}
                  cx={x}
                  cy={yScale(outlier)}
                  r={3.5}
                  fill={CHART_COLORS.outlier}
                  stroke={CHART_COLORS.white}
                  strokeWidth={1.5}
                >
                  <title>{`${group.name}: Aykırı değer ${formatNumber(outlier)}`}</title>
                </circle>
              ))}
            </g>
          );
        })}

        {/* X-axis tick labels (group names) */}
        {groups.map((group, index) => (
          <text
            key={`label-${group.name}-${index}`}
            x={groupXPositions[index]}
            y={plotBottom + 18}
            textAnchor="middle"
            fill={CHART_COLORS.tickColor}
            fontSize={CHART_FONT.tickLabel}
            fontFamily="system-ui, -apple-system, sans-serif"
          >
            {group.name}
          </text>
        ))}

        {/* Legend */}
        {renderLegend(legendItems, padding.left + 20, 16, 140)}
      </svg>
    </figure>
  );
}