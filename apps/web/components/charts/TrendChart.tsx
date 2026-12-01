'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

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

export function TrendChart({ spec, height = 360, title }: TrendChartProps) {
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

  const width = 800;
  const padding = { top: 55, right: 25, bottom: 45, left: 70 };

  const xValues = filteredPoints.map((p) => p.x);
  const yValues = filteredPoints.map((p) => p.y);

  let xMin = Math.min(...xValues);
  let xMax = Math.max(...xValues);
  let yMin = Math.min(...yValues);
  let yMax = Math.max(...yValues);

  const xRange = xMax - xMin;
  const yRange = yMax - yMin;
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

  const dataPath = pathFromPoints(filteredPoints);

  const ariaLabel = [
    title ?? 'Trend grafiği',
    `${filteredPoints.length} nokta`,
    center_line !== undefined ? `merkez: ${formatNumber(center_line)}` : '',
    trend_line !== undefined ? `regresyon: slope=${formatNumber(trend_line.slope)}, intercept=${formatNumber(trend_line.intercept)}` : '',
  ]
    .filter(Boolean)
    .join(', ');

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
              y1={y(tick)}
              x2={width - padding.right}
              y2={y(tick)}
              className="stroke-gray-100"
            />
            <text
              x={padding.left - 8}
              y={y(tick) + 4}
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
              x1={x(tick)}
              y1={padding.top}
              x2={x(tick)}
              y2={height - padding.bottom}
              className="stroke-gray-100"
            />
            <text
              x={x(tick)}
              y={height - padding.bottom + 18}
              textAnchor="middle"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {trend_line !== undefined && trendPathPoints.length >= 2 ? (
          <path
            d={pathFromPoints(trendPathPoints)}
            className="stroke-success"
            strokeWidth={1.5}
            strokeDasharray="5 3"
          />
        ) : null}

        {center_line !== undefined ? (
          <line
            x1={padding.left}
            y1={y(center_line)}
            x2={width - padding.right}
            y2={y(center_line)}
            className="stroke-gray-500"
            strokeDasharray="2 4"
            strokeWidth={1.5}
          />
        ) : null}

        <path d={dataPath} className="fill-none stroke-primary" strokeWidth={1.5} />

        {filteredPoints.map((point, index) => {
          const cx = x(point.x);
          const cy = y(point.y);
          return (
            <g key={index}>
              <circle cx={cx} cy={cy} r="2.5" className="fill-primary stroke-white" strokeWidth="1" />
              <title>{`${formatNumber(point.x)}, ${formatNumber(point.y)}`}</title>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}