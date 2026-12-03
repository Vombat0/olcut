'use client';

import { formatNumber } from '../../lib/format';
import {
  makeScale,
  niceTicks,
  pathFromPoints,
  smoothPathFromPoints,
  areaPathFromPoints,
  CHART_PADDING,
  CHART_WIDTH,
  CHART_HEIGHT,
  CHART_COLORS,
  CHART_FONT,
  GRADIENT_DEFS,
  renderYAxis,
  renderXBaseline,
  renderXTickLabels,
  renderLegend,
  type LegendItem,
} from '../../lib/chart-utils.tsx';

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
  height = CHART_HEIGHT,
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

  const width = CHART_WIDTH;
  const padding = CHART_PADDING;
  const plotBottom = height - padding.bottom;
  const plotRight = width - padding.right;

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

  const dataPoints = points.map((point) => ({
    x: scale.x(point.position),
    y: scale.y(point.value),
  }));
  const dataPath = pathFromPoints(dataPoints);
  const areaPath = areaPathFromPoints(dataPoints, plotBottom);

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

  // Legend items
  const legendItems: LegendItem[] = [
    { label: 'Veri', color: CHART_COLORS.series, type: 'line' },
    { label: 'Merkez', color: CHART_COLORS.center, type: 'dash', dashArray: '4 4' },
    { label: 'UCL/LCL', color: CHART_COLORS.ucl, type: 'dash', dashArray: '6 4' },
    { label: 'USL/LSL', color: CHART_COLORS.usl, type: 'dash', dashArray: '7 4' },
    { label: 'Hedef', color: CHART_COLORS.target, type: 'dash', dashArray: '2 4' },
    { label: 'İhlal', color: CHART_COLORS.violation, type: 'dot' },
  ];

  const xTickPoints = points.map((point, idx) => ({
    position: point.position,
    label: spec.x_labels?.[point.index] ?? String(point.index + 1),
  }));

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
        <defs>
          {/* Data area gradient */}
          <linearGradient id={GRADIENT_DEFS.dataArea.id} x1="0" y1="0" x2="0" y2="1">
            {GRADIENT_DEFS.dataArea.stops.map((stop, idx) => (
              <stop
                key={idx}
                offset={stop.offset}
                stopColor={stop.stopColor}
                stopOpacity={stop.stopOpacity}
              />
            ))}
          </linearGradient>
          {/* Zone 1σ gradient */}
          <linearGradient id={GRADIENT_DEFS.zone1Sigma.id} x1="0" y1="0" x2="0" y2="1">
            {GRADIENT_DEFS.zone1Sigma.stops.map((stop, idx) => (
              <stop
                key={idx}
                offset={stop.offset}
                stopColor={stop.stopColor}
                stopOpacity={stop.stopOpacity}
              />
            ))}
          </linearGradient>
          {/* Zone 2σ gradient */}
          <linearGradient id={GRADIENT_DEFS.zone2Sigma.id} x1="0" y1="0" x2="0" y2="1">
            {GRADIENT_DEFS.zone2Sigma.stops.map((stop, idx) => (
              <stop
                key={idx}
                offset={stop.offset}
                stopColor={stop.stopColor}
                stopOpacity={stop.stopOpacity}
              />
            ))}
          </linearGradient>
          {/* Zone 3σ gradient */}
          <linearGradient id={GRADIENT_DEFS.zone3Sigma.id} x1="0" y1="0" x2="0" y2="1">
            {GRADIENT_DEFS.zone3Sigma.stops.map((stop, idx) => (
              <stop
                key={idx}
                offset={stop.offset}
                stopColor={stop.stopColor}
                stopOpacity={stop.stopOpacity}
              />
            ))}
          </linearGradient>
        </defs>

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

        {/* Zone bands (3σ regions) */}
        {spec.zones && spec.sigma !== undefined && Number.isFinite(spec.sigma) ? (
          <g aria-hidden="true">
            {/* Zone C: 2σ to 3σ (outer) - both sides */}
            {[
              { upper: spec.zones.two_sigma_upper, lower: spec.zones.two_sigma_lower, id: GRADIENT_DEFS.zone3Sigma.id, mult: 3 },
              { upper: spec.zones.one_sigma_upper, lower: spec.zones.one_sigma_lower, id: GRADIENT_DEFS.zone2Sigma.id, mult: 2 },
              { upper: spec.center + spec.sigma, lower: spec.center - spec.sigma, id: GRADIENT_DEFS.zone1Sigma.id, mult: 1 },
            ].map((zone, zoneIdx) => {
              const sigma = spec.sigma!;
              const upper = zone.upper ?? (spec.center + zone.mult * sigma);
              const lower = zone.lower ?? (spec.center - zone.mult * sigma);
              if (!Number.isFinite(upper) || !Number.isFinite(lower)) return null;
              const yUpper = scale.y(upper);
              const yLower = scale.y(lower);
              if (yUpper >= yLower) return null; // Invalid
              return (
                <rect
                  key={`zone-band-${zoneIdx}`}
                  x={padding.left}
                  y={yUpper}
                  width={plotRight - padding.left}
                  height={yLower - yUpper}
                  fill={`url(#${zone.id})`}
                />
              );
            })}
          </g>
        ) : null}

        {/* Center line */}
        <line
          x1={padding.left}
          y1={scale.y(spec.center)}
          x2={plotRight}
          y2={scale.y(spec.center)}
          stroke={CHART_COLORS.center}
          strokeWidth={1.5}
          strokeDasharray="4 4"
        />

        {/* UCL / LCL */}
        <line
          x1={padding.left}
          y1={scale.y(spec.ucl)}
          x2={plotRight}
          y2={scale.y(spec.ucl)}
          stroke={CHART_COLORS.ucl}
          strokeWidth={1.5}
          strokeDasharray="6 4"
        />
        <line
          x1={padding.left}
          y1={scale.y(spec.lcl)}
          x2={plotRight}
          y2={scale.y(spec.lcl)}
          stroke={CHART_COLORS.lcl}
          strokeWidth={1.5}
          strokeDasharray="6 4"
        />

        {/* Spec limits with badges */}
        {spec.spec_limits?.usl !== undefined && Number.isFinite(spec.spec_limits.usl) ? (
          <g>
            <line
              x1={padding.left}
              y1={scale.y(spec.spec_limits.usl)}
              x2={plotRight}
              y2={scale.y(spec.spec_limits.usl)}
              stroke={CHART_COLORS.usl}
              strokeWidth={1.5}
              strokeDasharray="7 4"
            />
            <text
              x={plotRight - 4}
              y={scale.y(spec.spec_limits.usl) - 4}
              textAnchor="end"
              fill={CHART_COLORS.usl}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              USL {formatNumber(spec.spec_limits.usl)}
            </text>
          </g>
        ) : null}
        {spec.spec_limits?.lsl !== undefined && Number.isFinite(spec.spec_limits.lsl) ? (
          <g>
            <line
              x1={padding.left}
              y1={scale.y(spec.spec_limits.lsl)}
              x2={plotRight}
              y2={scale.y(spec.spec_limits.lsl)}
              stroke={CHART_COLORS.lsl}
              strokeWidth={1.5}
              strokeDasharray="7 4"
            />
            <text
              x={plotRight - 4}
              y={scale.y(spec.spec_limits.lsl) - 4}
              textAnchor="end"
              fill={CHART_COLORS.lsl}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              LSL {formatNumber(spec.spec_limits.lsl)}
            </text>
          </g>
        ) : null}
        {spec.spec_limits?.target !== undefined && Number.isFinite(spec.spec_limits.target) ? (
          <g>
            <line
              x1={padding.left}
              y1={scale.y(spec.spec_limits.target)}
              x2={plotRight}
              y2={scale.y(spec.spec_limits.target)}
              stroke={CHART_COLORS.target}
              strokeWidth={1.5}
              strokeDasharray="2 4"
            />
            <text
              x={plotRight - 4}
              y={scale.y(spec.spec_limits.target) - 4}
              textAnchor="end"
              fill={CHART_COLORS.target}
              fontSize={CHART_FONT.badge}
              fontWeight={500}
              fontFamily="system-ui, -apple-system, sans-serif"
            >
              Hedef {formatNumber(spec.spec_limits.target)}
            </text>
          </g>
        ) : null}

        {/* Area fill under data line */}
        <path
          d={areaPath}
          fill="url(#data-area-gradient)"
        />

        {/* Data line */}
        <path d={dataPath} fill="none" stroke={CHART_COLORS.series} strokeWidth={2} />

        {/* Data points with violations */}
        {points.map((point) => {
          const x = scale.x(point.position);
          const y = scale.y(point.value);
          const pointViolations = violationsByIndex.get(point.index) ?? [];

          return (
            <g key={point.index}>
              {/* Main data point */}
              <circle
                cx={x}
                cy={y}
                r={3}
                fill={CHART_COLORS.series}
                stroke={CHART_COLORS.white}
                strokeWidth={1.5}
              >
                <title>{`${spec.x_labels?.[point.index] ?? point.index + 1}: ${formatNumber(point.value)}`}</title>
              </circle>
              {/* Violation markers - modern "map pin" style */}
              {pointViolations.map((violation, violationIndex) => (
                <circle
                  key={`${point.index}-${violation.rule}-${violationIndex}`}
                  cx={x}
                  cy={y}
                  r={4}
                  fill={CHART_COLORS.violation}
                  stroke={CHART_COLORS.white}
                  strokeWidth={1.5}
                >
                  <title>{violation.label_tr ?? 'Kural ihlali'}</title>
                </circle>
              ))}
            </g>
          );
        })}

        {/* X-axis tick labels */}
        {renderXTickLabels({
          scale,
          points: xTickPoints,
          padding,
          plotBottom,
          labelStep,
        })}

        {/* Legend */}
        {showLegend && renderLegend(legendItems, padding.left + 40, 16, 130)}
      </svg>
    </figure>
  );
}