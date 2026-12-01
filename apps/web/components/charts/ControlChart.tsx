'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

export interface ControlChartProps {
  spec: {
    series: number[];
    x_labels?: string[];
    center: number;
    ucl: number;
    lcl: number;
    sigma?: number;
    spec_limits?: { usl?: number; lsl?: number; target?: number };
    violations?: Array<{ index: number; rule: number; label_tr: string }>;
    zones?: {
      one_sigma_upper?: number;
      one_sigma_lower?: number;
      two_sigma_upper?: number;
      two_sigma_lower?: number;
    };
  };
  height?: number;
  title?: string;
  showLegend?: boolean;
}

interface ChartPoint {
  index: number;
  position: number;
  value: number;
}

export function ControlChart({
  spec,
  height = 360,
  title,
  showLegend = true,
}: ControlChartProps) {
  const points: ChartPoint[] = spec.series
    .map((value, index) => ({ index, value }))
    .filter((point) => Number.isFinite(point.value))
    .map((point, position) => ({ ...point, position }));

  if (points.length < 2) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Grafik için en az 2 ölçüm gerekli
      </div>
    );
  }

  const width = 800;
  const padding = { top: 55, right: 25, bottom: 45, left: 70 };
  const candidateValues = [
    ...points.map((point) => point.value),
    spec.center,
    spec.ucl,
    spec.lcl,
    spec.spec_limits?.usl,
    spec.spec_limits?.lsl,
    spec.spec_limits?.target,
    spec.zones?.one_sigma_upper,
    spec.zones?.one_sigma_lower,
    spec.zones?.two_sigma_upper,
    spec.zones?.two_sigma_lower,
  ].filter((value): value is number => Number.isFinite(value));

  let rawMin = Math.min(...candidateValues);
  let rawMax = Math.max(...candidateValues);
  if (rawMin === rawMax) {
    rawMin -= 1;
    rawMax += 1;
  }

  const yTicks = niceTicks(rawMin, rawMax, 6);
  const yMin = yTicks[0] ?? rawMin;
  const yMax = yTicks[yTicks.length - 1] ?? rawMax;
  const scale = makeScale({
    width,
    height,
    padding,
    xCount: points.length,
    yMin,
    yMax,
  });
  const plotBottom = height - padding.bottom;
  const dataPath = pathFromPoints(
    points.map((point) => ({ x: scale.x(point.position), y: scale.y(point.value) })),
  );
  const labelStep = Math.max(1, Math.ceil(points.length / 10));
  const violationsByIndex = new Map<
    number,
    Array<{ index: number; rule: number; label_tr: string }>
  >();
  for (const violation of spec.violations ?? []) {
    const violations = violationsByIndex.get(violation.index) ?? [];
    violations.push(violation);
    violationsByIndex.set(violation.index, violations);
  }

  const ariaLabel = [
    title ?? 'Kontrol kartı',
    `${points.length} ölçüm`,
    `merkez ${formatNumber(spec.center)}`,
    `üst kontrol sınırı ${formatNumber(spec.ucl)}`,
    `alt kontrol sınırı ${formatNumber(spec.lcl)}`,
    `${spec.violations?.length ?? 0} ihlal`,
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
        {showLegend ? (
          <g aria-hidden="true" className="text-[10px] fill-gray-600">
            <line x1="455" y1="20" x2="475" y2="20" className="stroke-gray-600" strokeWidth="2" />
            <text x="480" y="23">Merkez</text>
            <line x1="535" y1="20" x2="555" y2="20" className="stroke-gray-500" strokeDasharray="5 3" />
            <text x="560" y="23">UCL/LCL</text>
            <line x1="625" y1="20" x2="645" y2="20" className="stroke-danger" strokeDasharray="5 3" />
            <text x="650" y="23">Spesifikasyon</text>
            <circle cx="757" cy="20" r="4" className="fill-danger" />
            <text x="766" y="23">İhlal</text>
          </g>
        ) : null}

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

        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />

        {spec.zones ? (
          <g aria-hidden="true" className="stroke-gray-300" strokeDasharray="3 4">
            {[
              spec.zones.one_sigma_upper,
              spec.zones.one_sigma_lower,
              spec.zones.two_sigma_upper,
              spec.zones.two_sigma_lower,
            ].map((value, index) =>
              value === undefined || !Number.isFinite(value) ? null : (
                <line
                  key={`zone-${index}`}
                  x1={padding.left}
                  y1={scale.y(value)}
                  x2={width - padding.right}
                  y2={scale.y(value)}
                />
              ),
            )}
          </g>
        ) : null}

        <line
          x1={padding.left}
          y1={scale.y(spec.ucl)}
          x2={width - padding.right}
          y2={scale.y(spec.ucl)}
          className="stroke-gray-500"
          strokeDasharray="6 4"
        />
        <line
          x1={padding.left}
          y1={scale.y(spec.lcl)}
          x2={width - padding.right}
          y2={scale.y(spec.lcl)}
          className="stroke-gray-500"
          strokeDasharray="6 4"
        />
        <line
          x1={padding.left}
          y1={scale.y(spec.center)}
          x2={width - padding.right}
          y2={scale.y(spec.center)}
          className="stroke-gray-600"
          strokeWidth="2"
        />

        {spec.spec_limits?.usl !== undefined && Number.isFinite(spec.spec_limits.usl) ? (
          <line
            x1={padding.left}
            y1={scale.y(spec.spec_limits.usl)}
            x2={width - padding.right}
            y2={scale.y(spec.spec_limits.usl)}
            className="stroke-danger"
            strokeDasharray="7 4"
          />
        ) : null}
        {spec.spec_limits?.lsl !== undefined && Number.isFinite(spec.spec_limits.lsl) ? (
          <line
            x1={padding.left}
            y1={scale.y(spec.spec_limits.lsl)}
            x2={width - padding.right}
            y2={scale.y(spec.spec_limits.lsl)}
            className="stroke-danger"
            strokeDasharray="7 4"
          />
        ) : null}
        {spec.spec_limits?.target !== undefined && Number.isFinite(spec.spec_limits.target) ? (
          <line
            x1={padding.left}
            y1={scale.y(spec.spec_limits.target)}
            x2={width - padding.right}
            y2={scale.y(spec.spec_limits.target)}
            className="stroke-success"
            strokeDasharray="2 4"
            strokeWidth="1.5"
          />
        ) : null}

        <path d={dataPath} className="fill-none stroke-primary" strokeWidth="2" />

        {points.map((point) => {
          const x = scale.x(point.position);
          const y = scale.y(point.value);
          const pointViolations = violationsByIndex.get(point.index) ?? [];

          return (
            <g key={point.index}>
              <circle cx={x} cy={y} r="3" className="fill-primary stroke-white" strokeWidth="1.5">
                <title>{`${spec.x_labels?.[point.index] ?? point.index + 1}: ${formatNumber(point.value)}`}</title>
              </circle>
              {pointViolations.map((violation, violationIndex) => (
                <circle
                  key={`${point.index}-${violation.rule}-${violationIndex}`}
                  cx={x}
                  cy={y}
                  r="5.5"
                  className="fill-danger stroke-white"
                  strokeWidth="2"
                >
                  <title>{violation.label_tr ?? 'Bilinmeyen ihlal'}</title>
                </circle>
              ))}
            </g>
          );
        })}

        {points.map((point) => {
          if (point.position % labelStep !== 0 && point.position !== points.length - 1) {
            return null;
          }
          return (
            <text
              key={`x-label-${point.index}`}
              x={scale.x(point.position)}
              y={plotBottom + 18}
              textAnchor="middle"
              className="fill-gray-500 text-[10px] tabular-nums"
            >
              {spec.x_labels?.[point.index] ?? point.index + 1}
            </text>
          );
        })}
      </svg>
    </figure>
  );
}
