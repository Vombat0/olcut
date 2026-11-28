'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

export interface HistogramProps {
  spec: {
    bins: Array<{ x0: number; x1: number; count: number }>;
    spec_limits?: { usl?: number; lsl?: number; target?: number };
    normal_curve?: Array<{ x: number; y: number }>;
  };
  height?: number;
  title?: string;
}

export function Histogram({ spec, height = 360, title }: HistogramProps) {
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

  const width = 800;
  const padding = { top: 30, right: 25, bottom: 55, left: 70 };
  const plotBottom = height - padding.bottom;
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
    padding.left + ((value - xMin) / (xMax - xMin)) * (width - padding.left - padding.right);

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

        {bins.map((bin) => {
          const left = x(bin.x0);
          const right = x(bin.x1);
          const barWidth = Math.max(1, right - left - 1);
          return (
            <g key={`${bin.x0}-${bin.x1}`}>
              <rect
                x={left}
                y={scale.y(bin.count)}
                width={barWidth}
                height={plotBottom - scale.y(bin.count)}
                className="fill-primary fill-opacity-70 stroke-primary"
              >
                <title>{`${formatNumber(bin.x0)}–${formatNumber(bin.x1)}: ${formatNumber(bin.count)}`}</title>
              </rect>
            </g>
          );
        })}

        {spec.spec_limits?.usl !== undefined && Number.isFinite(spec.spec_limits.usl) ? (
          <line
            x1={x(spec.spec_limits.usl)}
            y1={padding.top}
            x2={x(spec.spec_limits.usl)}
            y2={plotBottom}
            className="stroke-danger"
            strokeDasharray="6 4"
          >
            <title>{`USL: ${formatNumber(spec.spec_limits.usl)}`}</title>
          </line>
        ) : null}
        {spec.spec_limits?.lsl !== undefined && Number.isFinite(spec.spec_limits.lsl) ? (
          <line
            x1={x(spec.spec_limits.lsl)}
            y1={padding.top}
            x2={x(spec.spec_limits.lsl)}
            y2={plotBottom}
            className="stroke-danger"
            strokeDasharray="6 4"
          >
            <title>{`LSL: ${formatNumber(spec.spec_limits.lsl)}`}</title>
          </line>
        ) : null}
        {spec.spec_limits?.target !== undefined && Number.isFinite(spec.spec_limits.target) ? (
          <line
            x1={x(spec.spec_limits.target)}
            y1={padding.top}
            x2={x(spec.spec_limits.target)}
            y2={plotBottom}
            className="stroke-success"
            strokeDasharray="2 4"
          >
            <title>{`Hedef: ${formatNumber(spec.spec_limits.target)}`}</title>
          </line>
        ) : null}

        {normalPoints.length > 1 ? (
          <path
            d={pathFromPoints(
              normalPoints.map((point) => ({ x: x(point.x), y: scale.y(point.y) })),
            )}
            className="fill-none stroke-secondary"
            strokeWidth="2"
          />
        ) : null}

        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />
        {bins.map((bin, index) => {
          if (index % labelStep !== 0 && index !== bins.length - 1) return null;
          return (
            <text
              key={`x-label-${index}`}
              x={x(bin.x0)}
              y={plotBottom + 18}
              textAnchor="middle"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {formatNumber(bin.x0)}
            </text>
          );
        })}
      </svg>
    </figure>
  );
}
