'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks } from '../../lib/chart-utils.tsx';

export interface ScatterPlotProps {
  spec: {
    points: Array<{ x: number; y: number; label?: string }>;
    fit_line?: { slope: number; intercept: number; r2?: number };
  };
  height?: number;
  title?: string;
}

export function ScatterPlot({ spec, height = 360, title }: ScatterPlotProps) {
  const points = spec.points.filter(
    (point) => Number.isFinite(point.x) && Number.isFinite(point.y),
  );

  if (points.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Dağılım grafiği için nokta gerekli
      </div>
    );
  }

  const width = 800;
  const padding = { top: 30, right: 25, bottom: 50, left: 70 };
  const fit = spec.fit_line;
  const hasFit =
    fit !== undefined &&
    Number.isFinite(fit.slope) &&
    Number.isFinite(fit.intercept);

  const pointXMin = Math.min(...points.map((point) => point.x));
  const pointXMax = Math.max(...points.map((point) => point.x));
  const xValues = points.map((point) => point.x);
  const yValues = points.map((point) => point.y);
  if (hasFit) {
    yValues.push(
      fit.slope * pointXMin + fit.intercept,
      fit.slope * pointXMax + fit.intercept,
    );
  }

  let xMinRaw = Math.min(...xValues);
  let xMaxRaw = Math.max(...xValues);
  if (xMinRaw === xMaxRaw) {
    xMinRaw -= 0.5;
    xMaxRaw += 0.5;
  }
  let yMinRaw = Math.min(...yValues);
  let yMaxRaw = Math.max(...yValues);
  if (yMinRaw === yMaxRaw) {
    yMinRaw -= 0.5;
    yMaxRaw += 0.5;
  }

  const xTicks = niceTicks(xMinRaw, xMaxRaw, 6);
  const yTicks = niceTicks(yMinRaw, yMaxRaw, 6);
  const xMin = xTicks[0] ?? xMinRaw;
  const xMax = xTicks[xTicks.length - 1] ?? xMaxRaw;
  const yMin = yTicks[0] ?? yMinRaw;
  const yMax = yTicks[yTicks.length - 1] ?? yMaxRaw;
  const scale = makeScale({
    width,
    height,
    padding,
    xCount: Math.max(2, points.length),
    yMin,
    yMax,
  });
  const plotBottom = height - padding.bottom;
  const x = (value: number): number =>
    padding.left + ((value - xMin) / (xMax - xMin)) * (width - padding.left - padding.right);

  const ariaLabel = [
    title ?? 'Dağılım grafiği',
    `${points.length} nokta`,
    hasFit && fit.r2 !== undefined ? `R kare ${formatNumber(fit.r2, 3)}` : '',
  ]
    .filter(Boolean)
    .join(', ');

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
        {yTicks.map((tick) => (
          <g key={`y-${tick}`}>
            <line
              x1={padding.left}
              y1={scale.y(tick)}
              x2={width - padding.right}
              y2={scale.y(tick)}
              className="stroke-gray-100"
            />
            <text
              x={padding.left - 8}
              y={scale.y(tick) + 4}
              textAnchor="end"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {formatNumber(tick)}
            </text>
          </g>
        ))}

        {xTicks.map((tick) => (
          <text
            key={`x-${tick}`}
            x={x(tick)}
            y={plotBottom + 18}
            textAnchor="middle"
            className="fill-gray-500 text-[10px] tabular-nums"
          >
            {formatNumber(tick)}
          </text>
        ))}

        {hasFit ? (
          <>
            <line
              x1={x(pointXMin)}
              y1={scale.y(fit.slope * pointXMin + fit.intercept)}
              x2={x(pointXMax)}
              y2={scale.y(fit.slope * pointXMax + fit.intercept)}
              className="stroke-danger"
              strokeWidth="2"
            />
            <text
              x={width - padding.right}
              y={padding.top + 12}
              textAnchor="end"
              className="fill-danger text-[10px] font-medium"
            >
              {fit.r2 !== undefined ? `Uygun çizgi (R²=${formatNumber(fit.r2, 3)})` : 'Uygun çizgi'}
            </text>
          </>
        ) : null}

        {points.map((point, index) => (
          <circle
            key={`${point.x}-${point.y}-${index}`}
            cx={x(point.x)}
            cy={scale.y(point.y)}
            r="4"
            className="fill-primary fill-opacity-80 stroke-white"
            strokeWidth="1"
          >
            <title>
              {point.label ?? `${formatNumber(point.x)}, ${formatNumber(point.y)}`}
            </title>
          </circle>
        ))}

        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />
      </svg>
    </figure>
  );
}
