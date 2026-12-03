'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils.tsx';

interface OperatorChartSpec {
  operators: Array<{
    name: string;
    points: Array<{ x: string; y: number }>;
    center: number;
    ucl: number;
    lcl: number;
  }>;
}

interface MiniChartProps {
  spec: OperatorChartSpec;
  chartType: 'xbar' | 'r';
  height?: number;
  title?: string;
}

function MiniOperatorChart({
  operator,
  chartType,
  index,
  height = 180,
}: {
  operator: {
    name: string;
    points: Array<{ x: string; y: number }>;
    center: number;
    ucl: number;
    lcl: number;
  };
  chartType: 'xbar' | 'r';
  index: number;
  height?: number;
}) {
  const { name, points, center, ucl, lcl } = operator;
  const filteredPoints = points.filter((p) => Number.isFinite(p.y));

  if (filteredPoints.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-4 text-sm text-gray-600">
        <div className="font-medium text-gray-900 mb-2">{name}</div>
        Veri yok
      </div>
    );
  }

  const width = 320;
  const padding = { top: 35, right: 15, bottom: 40, left: 50 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;

  const yValues = filteredPoints.map((p) => p.y);
  const allValues = [...yValues, center, ucl, lcl].filter(Number.isFinite);
  let yMin = Math.min(...allValues);
  let yMax = Math.max(...allValues);
  const yRange = yMax - yMin;
  yMin -= yRange * 0.1;
  yMax += yRange * 0.1;
  if (yMin === yMax) {
    yMin -= 1;
    yMax += 1;
  }

  const yTicks = niceTicks(yMin, yMax, 4);
  const yScale = (value: number): number =>
    padding.top + ((yMax - value) / (yMax - yMin)) * plotHeight;

  const xScale = (i: number): number => {
    if (filteredPoints.length <= 1) return padding.left + plotWidth / 2;
    return padding.left + (i / (filteredPoints.length - 1)) * plotWidth;
  };

  const plotBottom = height - padding.bottom;
  const dataPoints = filteredPoints.map((point, i) => ({
    x: xScale(i),
    y: yScale(point.y),
  }));
  const dataPath = pathFromPoints(dataPoints);

  const ariaLabel = [
    `${name} - ${chartType === 'xbar' ? 'X̄' : 'R'} Kartı`,
    `${filteredPoints.length} nokta`,
    `merkez ${formatNumber(center)}`,
    `UCL ${formatNumber(ucl)}`,
    `LCL ${formatNumber(lcl)}`,
  ].join(', ');

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm min-w-[340px] flex-shrink-0">
      <div className="font-semibold text-slate-900 text-sm mb-2 flex items-center gap-2">
        <span className="px-2 py-0.5 rounded text-xs bg-slate-100 text-slate-700">{name}</span>
        <span className="px-2 py-0.5 rounded text-xs bg-slate-100 text-slate-700">
          {chartType === 'xbar' ? 'X̄' : 'R'}
        </span>
      </div>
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
              x={padding.left - 6}
              y={yScale(tick) + 3}
              textAnchor="end"
              className="fill-gray-500 text-[8px] tabular-nums"
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {/* Control lines */}
        <line
          x1={padding.left}
          y1={yScale(ucl)}
          x2={width - padding.right}
          y2={yScale(ucl)}
          className="stroke-red-500"
          strokeDasharray="4 3"
          strokeWidth="1"
        >
          <title>{`UCL: ${formatNumber(ucl)}`}</title>
        </line>
        <line
          x1={padding.left}
          y1={yScale(center)}
          x2={width - padding.right}
          y2={yScale(center)}
          className="stroke-gray-600"
          strokeWidth="1.5"
        >
          <title>{`Merkez: ${formatNumber(center)}`}</title>
        </line>
        <line
          x1={padding.left}
          y1={yScale(lcl)}
          x2={width - padding.right}
          y2={yScale(lcl)}
          className="stroke-red-500"
          strokeDasharray="4 3"
          strokeWidth="1"
        >
          <title>{`LCL: ${formatNumber(lcl)}`}</title>
        </line>

        {/* Data line */}
        <path d={dataPath} className="fill-none stroke-blue-600" strokeWidth="1.5" />

        {/* Data points */}
        {filteredPoints.map((point, i) => (
          <g key={i}>
            <circle cx={dataPoints[i].x} cy={dataPoints[i].y} r="3" className="fill-blue-600 stroke-white" strokeWidth="1" />
            <title>{point.x}: {formatNumber(point.y)}</title>
          </g>
        ))}

        {/* X-axis baseline */}
        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />

        {/* X-axis labels */}
        {filteredPoints.map((point, i) => {
          if (i % Math.max(1, Math.ceil(filteredPoints.length / 8)) !== 0 && i !== filteredPoints.length - 1) {
            return null;
          }
          return (
            <text
              key={`x-${i}`}
              x={dataPoints[i].x}
              y={plotBottom + 14}
              textAnchor="middle"
              className="fill-gray-500 text-[7px]"
            >
              {point.x}
            </text>
          );
        })}
      </svg>
      <div className="mt-2 grid grid-cols-3 gap-1 text-[9px] text-slate-600">
        <div>CL: {formatNumber(center)}</div>
        <div>UCL: {formatNumber(ucl)}</div>
        <div>LCL: {formatNumber(lcl)}</div>
      </div>
    </div>
  );
}

export interface GageOperatorXbarChartProps {
  spec: OperatorChartSpec;
  height?: number;
  title?: string;
}

export interface GageOperatorRChartProps {
  spec: OperatorChartSpec;
  height?: number;
  title?: string;
}

export function GageOperatorXbarChart({ spec, height = 200, title }: GageOperatorXbarChartProps) {
  return (
    <figure className="w-full">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">
          {title}
        </figcaption>
      ) : null}
      <div className="flex flex-wrap gap-4" role="list" aria-label="Operatör X̄ Kartları">
        {spec.operators.map((operator, index) => (
          <MiniOperatorChart key={index} operator={operator} chartType="xbar" index={index} height={height} />
        ))}
      </div>
    </figure>
  );
}

export function GageOperatorRChart({ spec, height = 200, title }: GageOperatorRChartProps) {
  return (
    <figure className="w-full">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">
          {title}
        </figcaption>
      ) : null}
      <div className="flex flex-wrap gap-4" role="list" aria-label="Operatör R Kartları">
        {spec.operators.map((operator, index) => (
          <MiniOperatorChart key={index} operator={operator} chartType="r" index={index} height={height} />
        ))}
      </div>
    </figure>
  );
}