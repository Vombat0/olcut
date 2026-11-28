'use client';

import { formatNumber, formatPercent } from '../../lib/format';
import { makeScale, niceTicks, pathFromPoints } from '../../lib/chart-utils';

export interface ParetoChartProps {
  spec: {
    categories: Array<{ name: string; count: number; cumulative_pct: number }>;
  };
  height?: number;
  title?: string;
}

export function ParetoChart({ spec, height = 380, title }: ParetoChartProps) {
  const categories = spec.categories
    .filter((category) => Number.isFinite(category.count) && category.count >= 0)
    .sort((left, right) => right.count - left.count);

  if (categories.length === 0) {
    return (
      <div className="rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
        Pareto grafiği için kategori gerekli
      </div>
    );
  }

  const width = 800;
  const padding = { top: 35, right: 65, bottom: 80, left: 65 };
  const plotBottom = height - padding.bottom;
  const maxCountRaw = Math.max(...categories.map((category) => category.count), 1);
  const countTicks = niceTicks(0, maxCountRaw, 6);
  const countMax = countTicks[countTicks.length - 1] ?? maxCountRaw;
  const scale = makeScale({
    width,
    height,
    padding,
    xCount: categories.length,
    yMin: 0,
    yMax: countMax,
  });
  const percentScale = makeScale({
    width,
    height,
    padding,
    xCount: categories.length,
    yMin: 0,
    yMax: 100,
  });
  const total = categories.reduce((sum, category) => sum + category.count, 0);
  let runningTotal = 0;
  const cumulativePoints = categories.map((category, index) => {
    runningTotal += category.count;
    const cumulativePct = total > 0 ? (runningTotal / total) * 100 : category.cumulative_pct;
    return {
      x: scale.x(index),
      y: percentScale.y(cumulativePct),
      pct: cumulativePct,
    };
  });
  const barWidth = Math.max(
    4,
    ((width - padding.left - padding.right) / categories.length) * 0.7,
  );

  const ariaLabel = [
    title ?? 'Pareto grafiği',
    `${categories.length} kategori`,
    `toplam ${formatNumber(total)}`,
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
        <g aria-hidden="true" className="text-[10px] fill-gray-600">
          <rect x="560" y="10" width="10" height="10" className="fill-primary" />
          <text x="576" y="19">Sıklık</text>
          <line x1="630" y1="15" x2="650" y2="15" className="stroke-warning" strokeWidth="2" />
          <text x="656" y="19">Kümülatif %</text>
        </g>

        {countTicks.map((tick) => (
          <g key={`count-${tick}`}>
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

        {[0, 20, 40, 60, 80, 100].map((tick) => (
          <text
            key={`percent-${tick}`}
            x={width - padding.right + 8}
            y={percentScale.y(tick) + 4}
            className="fill-gray-500 text-[10px] tabular-nums"
          >
            {formatPercent(tick, 0)}
          </text>
        ))}

        {categories.map((category, index) => {
          const x = scale.x(index);
          const y = scale.y(category.count);
          return (
            <g key={`${category.name}-${index}`}>
              <rect
                x={x - barWidth / 2}
                y={y}
                width={barWidth}
                height={plotBottom - y}
                className="fill-primary fill-opacity-80 stroke-primary"
              >
                <title>{`${category.name}: ${formatNumber(category.count)}`}</title>
              </rect>
              <text
                x={x}
                y={Math.max(padding.top + 10, y - 5)}
                textAnchor="middle"
                className="fill-gray-600 text-[9px] tabular-nums"
              >
                {formatNumber(category.count, 0)}
              </text>
            </g>
          );
        })}

        <line
          x1={padding.left}
          y1={percentScale.y(80)}
          x2={width - padding.right}
          y2={percentScale.y(80)}
          className="stroke-danger"
          strokeDasharray="7 4"
        />
        <text
          x={width - padding.right - 4}
          y={percentScale.y(80) - 5}
          textAnchor="end"
          className="fill-danger text-[9px] font-medium"
        >
          %80 eşiği
        </text>

        <path
          d={pathFromPoints(cumulativePoints)}
          className="fill-none stroke-warning"
          strokeWidth="2"
        />
        {cumulativePoints.map((point, index) => (
          <circle
            key={`cumulative-${index}`}
            cx={point.x}
            cy={point.y}
            r="3"
            className="fill-warning stroke-white"
          >
            <title>{`Kümülatif: ${formatPercent(point.pct)}`}</title>
          </circle>
        ))}

        <line
          x1={padding.left}
          y1={plotBottom}
          x2={width - padding.right}
          y2={plotBottom}
          className="stroke-gray-300"
        />
        {categories.map((category, index) => (
          <text
            key={`label-${category.name}-${index}`}
            x="0"
            y="0"
            textAnchor="end"
            transform={`translate(${scale.x(index)} ${plotBottom + 14}) rotate(-35)`}
            className="fill-gray-600 text-[9px]"
          >
            {category.name}
          </text>
        ))}
      </svg>
    </figure>
  );
}
