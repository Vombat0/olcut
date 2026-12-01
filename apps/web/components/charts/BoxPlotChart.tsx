'use client';

import { formatNumber } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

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

export function BoxPlotChart({ spec, height = 360, title }: BoxPlotChartProps) {
  const { groups } = spec;

  if (groups.length === 0) {
    return <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">Kutup grafiği için veri gerekli</div>;
  }

  const width = 800;
  const padding = { top: 40, right: 25, bottom: 60, left: 70 };

  const allWhiskerValues = groups.flatMap((g) => [g.whisker_low, g.whisker_high]);
  const allOutlierValues = groups.flatMap((g) => g.outliers ?? []);
  const allValues = [...allWhiskerValues, ...allOutlierValues];

  let yMin = Math.min(...allValues);
  let yMax = Math.max(...allValues);

  const yRange = yMax - yMin;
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

  return (
    <figure className="w-full rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      {title ? (
        <figcaption className="mb-2 text-sm font-semibold text-gray-900">{title}</figcaption>
      ) : null}
      <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full" role="img" aria-label={ariaLabel}>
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

        {groups.map((group, groupIndex) => {
          const x = groupXPositions[groupIndex];
          const q1y = yScale(group.q1);
          const q3y = yScale(group.q3);
          const mediany = yScale(group.median);
          const whisker_lowy = yScale(group.whisker_low);
          const whisker_highy = yScale(group.whisker_high);

          const boxWidth = Math.max(1, (width - padding.left - padding.right) / groups.length - 8);
          const boxLeft = x - boxWidth / 2;

          const whiskerPath = `M${x}${whisker_lowy}L${x}${whisker_highy}`;

          return (
            <g key={groupIndex}>
              <path d={whiskerPath} className="stroke-gray-600" strokeWidth="2" />
              <rect
                x={boxLeft}
                y={Math.min(q1y, q3y)}
                width={boxWidth}
                height={Math.abs(q3y - q1y)}
                className="fill-primary fill-opacity-40 stroke-primary"
              />
              <line
                x1={x - boxWidth / 4}
                x2={x + boxWidth / 4}
                y1={mediany}
                y2={mediany}
                className="stroke-primary"
                strokeWidth="2"
              />
              {group.outliers?.map((outlier, oIndex) => (
                <circle
                  key={`${groupIndex}-${oIndex}`}
                  cx={x}
                  cy={yScale(outlier)}
                  r="2.5"
                  className="fill-danger stroke-white"
                  strokeWidth="1"
                />
              ))}
            </g>
          );
        })}
      </svg>
    </figure>
  );
}