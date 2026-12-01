'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

export interface QQPlotProps {
  spec: { theoretical: number[]; sample: number[] };
  height?: number;
  title?: string;
}

export function QQPlot({ spec, height = 360, title }: QQPlotProps) {
  const { theoretical, sample } = spec;
  const n = Math.min(theoretical.length, sample.length);
  if (n === 0) {
    return <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">Q-Q grafiği için veri yok</div>;
  }

  const sortedTheory = [...theoretical].sort((a, b) => a - b).slice(0, n);
  const sortedSample = [...sample].sort((a, b) => a - b).slice(0, n);

  const width = 800;
  const padding = { top: 55, right: 25, bottom: 45, left: 70 };

  const xMin = Math.min(...sortedTheory);
  const xMax = Math.max(...sortedTheory);
  const yMin = Math.min(...sortedSample);
  const yMax = Math.max(...sortedSample);
  const rangeX = xMax - xMin;
  const rangeY = yMax - yMin;
  const xScalePadding = rangeX * 0.1;
  const yScalePadding = rangeY * 0.1;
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

  const dataPath = pathFromPoints(points);

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full" role="img">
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
        {xTicks.map((tick) => (
          <g key={`x-${tick}`}>
            <line
              x1={xScale(tick)}
              y1={padding.top}
              x2={xScale(tick)}
              y2={height - padding.bottom}
              className="stroke-gray-100"
            />
            <text
              x={xScale(tick)}
              y={height - padding.bottom + 18}
              textAnchor="middle"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}
        {/* y=x reference line from min(theoretical) to max(theoretical) */}
        <line
          x1={xScale(xMin)}
          y1={yScale(xMin)}
          x2={xScale(xMax)}
          y2={yScale(xMax)}
          className="stroke-success"
          strokeWidth="2"
          strokeDasharray="4 4"
        />
        {points.map((pt, i) => (
          <g key={i}>
            <circle cx={xScale(pt.x)} cy={yScale(pt.y)} r="3.5" className="fill-primary stroke-white" strokeWidth="1" />
            <title>{`Theoretical: ${formatNumber(pt.x)} - ${formatNumber(pt.y)}`}</title>
          </g>
        ))}
      </svg>
    </figure>
  );
}