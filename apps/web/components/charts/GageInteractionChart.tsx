'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils.tsx';

export interface GageInteractionChartProps {
  spec: {
    parts: string[];
    operators: Array<{
      name: string;
      means: number[];
    }>;
    overall_mean: number;
  };
  height?: number;
  title?: string;
}

const OPERATOR_COLORS = ['#2563eb', '#059669', '#d97706', '#dc2626', '#7c3aed', '#db2777', '#0891b2', '#65a30d'];

export function GageInteractionChart({ spec, height = 420, title }: GageInteractionChartProps) {
  const { parts, operators, overall_mean } = spec;

  if (!operators || operators.length === 0 || !parts || parts.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Etkileşim grafiği için veri gerekli
      </div>
    );
  }

  const width = 800;
  const padding = { top: 55, right: 160, bottom: 60, left: 70 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;

  // Collect all values for scaling
  const allMeans = operators.flatMap((op) => op.means).filter(Number.isFinite);
  const allValues = [...allMeans, overall_mean].filter(Number.isFinite);

  if (allValues.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Etkileşim grafiği için geçerli veri gerekli
      </div>
    );
  }

  let yMin = Math.min(...allValues);
  let yMax = Math.max(...allValues);
  const yRange = yMax - yMin;
  yMin -= yRange * 0.15;
  yMax += yRange * 0.15;
  if (yMin === yMax) {
    yMin -= 1;
    yMax += 1;
  }

  const yTicks = niceTicks(yMin, yMax, 6);
  const yScale = (value: number): number =>
    padding.top + ((yMax - value) / (yMax - yMin)) * plotHeight;

  const xScale = (index: number): number => {
    if (parts.length <= 1) return padding.left + plotWidth / 2;
    return padding.left + (index / (parts.length - 1)) * plotWidth;
  };

  const plotBottom = height - padding.bottom;

  const ariaLabel = [
    title ?? 'Operatör-Parça Etkileşim Grafiği',
    `${operators.length} operatör`,
    `${parts.length} parça`,
    `genel ortalama ${formatNumber(overall_mean)}`,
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
        {/* Y-axis grid and labels */}
        {yTicks.map((tick) => (
          <g key={`y-${tick}`}>
            <line
              x1={padding.left}
              y1={yScale(tick)}
              x2={width - padding.right}
              y2={yScale(tick)}
              className="stroke-gray-100"
            />
            <text
              x={padding.left - 8}
              y={yScale(tick) + 4}
              textAnchor="end"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {/* Overall mean reference line */}
        <line
          x1={padding.left}
          y1={yScale(overall_mean)}
          x2={width - padding.right}
          y2={yScale(overall_mean)}
          className="stroke-gray-400"
          strokeDasharray="4 4"
          strokeWidth="1"
        >
          <title>{`Genel Ortalama: ${formatNumber(overall_mean)}`}</title>
        </line>
        <text
          x={width - padding.right - 4}
          y={yScale(overall_mean) - 6}
          textAnchor="end"
          className="fill-gray-500 text-[9px]"
        >
          Genel Ort.
        </text>

        {/* Operator lines */}
        {operators.map((operator, opIndex) => {
          const color = OPERATOR_COLORS[opIndex % OPERATOR_COLORS.length];
          const points = operator.means
            .map((mean, partIndex) => ({
              x: xScale(partIndex),
              y: Number.isFinite(mean) ? yScale(mean) : null,
              mean,
              partIndex,
            }))
            .filter((p): p is { x: number; y: number; mean: number; partIndex: number } => p.y !== null);

          if (points.length < 2) return null;

          const pathData = pathFromPoints(points);

          return (
            <g key={opIndex} stroke={color} strokeWidth="2" fill="none">
              <path d={pathData} />
              {points.map((point, pointIndex) => (
                <g key={pointIndex}>
                  <circle cx={point.x} cy={point.y} r="4" fill={color} stroke="white" strokeWidth="1.5" />
                  <title>
                    {operator.name} - {parts[point.partIndex]}: {formatNumber(point.mean)}
                  </title>
                </g>
              ))}
            </g>
          );
        })}

        {/* X-axis baseline */}
        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />

        {/* X-axis labels (part names) */}
        {parts.map((part, index) => (
          <text
            key={`x-${index}`}
            x={xScale(index)}
            y={plotBottom + 20}
            textAnchor="middle"
            className="fill-gray-500 text-[10px]"
          >
            {part}
          </text>
        ))}

        {/* Legend */}
        <g transform={`translate(${width - padding.right + 10}, ${padding.top})`} className="text-[11px]" aria-hidden="true">
          {operators.map((operator, opIndex) => {
            const color = OPERATOR_COLORS[opIndex % OPERATOR_COLORS.length];
            return (
              <g key={opIndex} transform={`translate(0, ${opIndex * 22})`}>
                <line x1="0" y1="8" x2="24" y2="8" stroke={color} strokeWidth="2" />
                <circle cx="12" cy="8" r="4" fill={color} stroke="white" strokeWidth="1.5" />
                <text x="30" y="12" className="fill-gray-700">{operator.name}</text>
              </g>
            );
          })}
          <g transform={`translate(0, ${operators.length * 22 + 8})`}>
            <line x1="0" y1="8" x2="24" y2="8" className="stroke-gray-400" strokeDasharray="4 4" strokeWidth="1" />
            <text x="30" y="12" className="fill-gray-500">Genel Ortalama</text>
          </g>
        </g>
      </svg>
    </figure>
  );
}