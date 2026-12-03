export interface ChartScale {
  x: (i: number) => number;
  y: (v: number) => number;
  invertY: (py: number) => number;
}

// Modern padding standard for all charts
export const CHART_PADDING = { top: 24, right: 24, bottom: 44, left: 64 };
export const CHART_WIDTH = 800;
export const CHART_HEIGHT = 360;

export function makeScale(opts: {
  width: number;
  height: number;
  padding: { top: number; right: number; bottom: number; left: number };
  xCount: number;
  yMin: number;
  yMax: number;
}): ChartScale {
  const { width, height, padding, xCount, yMin, yMax } = opts;
  const plotWidth = Math.max(0, width - padding.left - padding.right);
  const plotHeight = Math.max(0, height - padding.top - padding.bottom);
  const valueRange = yMax - yMin;

  const x = (i: number): number => {
    if (xCount <= 1) return padding.left + plotWidth / 2;
    return padding.left + (i / (xCount - 1)) * plotWidth;
  };

  const y = (value: number): number => {
    if (valueRange === 0) return padding.top + plotHeight / 2;
    return padding.top + ((yMax - value) / valueRange) * plotHeight;
  };

  const invertY = (pixelY: number): number => {
    if (valueRange === 0 || plotHeight === 0) return yMin;
    return yMin + ((padding.top + plotHeight - pixelY) / plotHeight) * valueRange;
  };

  return { x, y, invertY };
}

function niceNumber(range: number): number {
  const exponent = Math.floor(Math.log10(range));
  const fraction = range / 10 ** exponent;
  let niceFraction: number;

  if (fraction < 1.5) niceFraction = 1;
  else if (fraction < 3) niceFraction = 2;
  else if (fraction < 7) niceFraction = 5;
  else niceFraction = 10;

  return niceFraction * 10 ** exponent;
}

export function niceTicks(min: number, max: number, count = 5): number[] {
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [];

  const lower = Math.min(min, max);
  const upper = Math.max(min, max);
  const tickCount = Math.max(2, Math.trunc(count));

  if (lower === upper) return [lower];

  const roughStep = (upper - lower) / (tickCount - 1);
  const step = niceNumber(roughStep);
  const niceMin = Math.floor(lower / step) * step;
  const niceMax = Math.ceil(upper / step) * step;
  const precision = Math.max(0, -Math.floor(Math.log10(step)) + 1);
  const ticks: number[] = [];

  for (let value = niceMin; value <= niceMax + step / 2; value += step) {
    ticks.push(Number(value.toFixed(precision)));
  }

  return ticks;
}

export function pathFromPoints(points: Array<{ x: number; y: number }>): string {
  if (points.length === 0) return '';
  if (points.length === 1) return `M${points[0].x},${points[0].y}`;

  return points
    .map((point, index) => `${index === 0 ? 'M' : 'L'}${point.x},${point.y}`)
    .join(' ');
}

// Smooth curve path for normal distribution / trend lines
export function smoothPathFromPoints(points: Array<{ x: number; y: number }>, tension = 0.4): string {
  if (points.length === 0) return '';
  if (points.length === 1) return `M${points[0].x},${points[0].y}`;
  if (points.length === 2) return `M${points[0].x},${points[0].y} L${points[1].x},${points[1].y}`;

  let path = `M${points[0].x},${points[0].y}`;

  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i > 0 ? i - 1 : i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2 < points.length ? i + 2 : i + 1];

    const cp1x = p1.x + (p2.x - p0.x) * tension / 6;
    const cp1y = p1.y + (p2.y - p0.y) * tension / 6;
    const cp2x = p2.x - (p3.x - p1.x) * tension / 6;
    const cp2y = p2.y - (p3.y - p1.y) * tension / 6;

    path += ` C${cp1x},${cp1y} ${cp2x},${cp2y} ${p2.x},${p2.y}`;
  }

  return path;
}

// Area fill path under a line
export function areaPathFromPoints(
  points: Array<{ x: number; y: number }>,
  baseline: number
): string {
  if (points.length === 0) return '';
  const first = points[0];
  const last = points[points.length - 1];
  let path = `M${first.x},${baseline} L${first.x},${first.y}`;
  path += ' ' + pathFromPoints(points).slice(1);
  path += ` L${last.x},${baseline} Z`;
  return path;
}

// Gradient definitions for SVG defs
export const GRADIENT_DEFS = {
  // Subtle area fill under data line
  dataArea: {
    id: 'data-area-gradient',
    stops: [
      { offset: '0%', stopColor: '#2563eb', stopOpacity: '0.06' },
      { offset: '100%', stopColor: '#2563eb', stopOpacity: '0' },
    ],
  },
  // Zone bands for control chart
  zone1Sigma: {
    id: 'zone-1sigma-gradient',
    stops: [
      { offset: '0%', stopColor: '#ecfdf5', stopOpacity: '0.6' },
      { offset: '100%', stopColor: '#ecfdf5', stopOpacity: '0.3' },
    ],
  },
  zone2Sigma: {
    id: 'zone-2sigma-gradient',
    stops: [
      { offset: '0%', stopColor: '#fefce8', stopOpacity: '0.6' },
      { offset: '100%', stopColor: '#fefce8', stopOpacity: '0.3' },
    ],
  },
  zone3Sigma: {
    id: 'zone-3sigma-gradient',
    stops: [
      { offset: '0%', stopColor: '#fef2f2', stopOpacity: '0.6' },
      { offset: '100%', stopColor: '#fef2f2', stopOpacity: '0.3' },
    ],
  },
  // Histogram bar hover
  histogramBar: {
    id: 'histogram-bar-gradient',
    stops: [
      { offset: '0%', stopColor: '#3b82f6', stopOpacity: '0.85' },
      { offset: '100%', stopColor: '#2563eb', stopOpacity: '0.9' },
    ],
  },
} as const;

// Color palette constants
export const CHART_COLORS = {
  // Primary series
  series: '#2563eb',           // blue-600
  seriesHover: '#1d4ed8',      // blue-700
  seriesLight: '#3b82f6',      // blue-500
  
  // Violations / alerts
  violation: '#dc2626',        // red-600
  violationHover: '#b91c1c',   // red-700
  
  // Center line
  center: '#6b7280',           // gray-500
  
  // Control limits
  ucl: '#dc2626',              // red-600
  lcl: '#dc2626',              // red-600
  
  // Specification limits
  usl: '#e11d48',              // rose-600
  lsl: '#e11d48',              // rose-600
  target: '#0ea5e9',           // sky-500
  
  // Reference / grid
  gridLine: '#f3f4f6',         // gray-100
  axisLine: '#d1d5db',         // gray-300
  tickColor: '#6b7280',        // gray-500
  labelColor: '#6b7280',       // gray-500
  
  // Normal curve / secondary
  normalCurve: '#9333ea',      // purple-600
  
  // Trend line
  trendLine: '#059669',        // emerald-600
  
  // Pareto cumulative
  cumulative: '#d97706',       // amber-600
  
  // Box plot
  boxFill: '#3b82f6',          // blue-500
  boxStroke: '#2563eb',        // blue-600
  medianLine: '#2563eb',       // blue-600
  whisker: '#6b7280',          // gray-500
  outlier: '#dc2626',          // red-600
  
  // QQ Plot
  qqPoint: '#2563eb',          // blue-600
  qqReference: '#374151',      // gray-700
  
  // White for outlines
  white: '#ffffff',
} as const;

// Standard font sizes
export const CHART_FONT = {
  axisLabel: '11px',
  tickLabel: '11px',
  badge: '10px',
  legend: '11px',
  title: '13px',
} as const;

// Helper to create badge/label for spec limits
export function createSpecBadge(
  x: number,
  y: number,
  text: string,
  backgroundColor: string,
  textColor = '#ffffff',
  width = 56,
  height = 16
): JSX.Element {
  return (
    <g>
      <rect
        x={x - width / 2}
        y={y - height}
        width={width}
        height={height}
        rx={4}
        fill={backgroundColor}
      />
      <text
        x={x}
        y={y - 3}
        textAnchor="middle"
        fill={textColor}
        fontSize={CHART_FONT.badge}
        fontWeight={500}
      >
        {text}
      </text>
    </g>
  );
}

// Helper to render Y-axis grid and ticks
export interface AxisConfig {
  scale: ChartScale;
  ticks: number[];
  padding: typeof CHART_PADDING;
  width: number;
  labelFormatter?: (value: number) => string;
}

export function renderYAxis(config: AxisConfig) {
  const { scale, ticks, padding, width, labelFormatter } = config;
  const plotRight = width - padding.right;
  
  return ticks.map((tick) => (
    <g key={`y-${tick}`}>
      <line
        x1={padding.left}
        y1={scale.y(tick)}
        x2={plotRight}
        y2={scale.y(tick)}
        stroke={CHART_COLORS.gridLine}
        strokeWidth={1}
      />
      <text
        x={padding.left - 8}
        y={scale.y(tick) + 4}
        textAnchor="end"
        fill={CHART_COLORS.tickColor}
        fontSize={CHART_FONT.tickLabel}
        fontFamily="system-ui, -apple-system, sans-serif"
        style={{ fontVariantNumeric: 'tabular-nums' }}
      >
        {labelFormatter ? labelFormatter(tick) : tick.toLocaleString('tr-TR')}
      </text>
    </g>
  ));
}

// Helper to render X-axis baseline
export function renderXBaseline(config: { padding: typeof CHART_PADDING; width: number; plotBottom: number }) {
  const { padding, width, plotBottom } = config;
  return (
    <line
      x1={padding.left}
      y1={plotBottom}
      x2={width - padding.right}
      y2={plotBottom}
      stroke={CHART_COLORS.axisLine}
      strokeWidth={1}
    />
  );
}

// Helper to render X-axis tick labels
export function renderXTickLabels(config: {
  scale: ChartScale;
  points: Array<{ position: number; label: string }>;
  padding: typeof CHART_PADDING;
  plotBottom: number;
  labelStep?: number;
}) {
  const { scale, points, padding, plotBottom, labelStep = 1 } = config;
  
  return points.map((point, index) => {
    if (index % labelStep !== 0 && index !== points.length - 1) return null;
    return (
      <text
        key={`x-label-${index}`}
        x={scale.x(point.position)}
        y={plotBottom + 18}
        textAnchor="middle"
        fill={CHART_COLORS.tickColor}
        fontSize={CHART_FONT.tickLabel}
        fontFamily="system-ui, -apple-system, sans-serif"
        style={{ fontVariantNumeric: 'tabular-nums' }}
      >
        {point.label}
      </text>
    );
  });
}

// Legend chip component
export interface LegendItem {
  label: string;
  color: string;
  type: 'line' | 'dot' | 'dash' | 'bar';
  dashArray?: string;
}

export function renderLegend(
  items: LegendItem[],
  x: number,
  y: number,
  spacing = 120
) {
  return (
    <g aria-hidden="true" fontSize={CHART_FONT.legend} fontFamily="system-ui, -apple-system, sans-serif" fill={CHART_COLORS.labelColor}>
      {items.map((item, index) => (
        <g key={item.label} transform={`translate(${x + index * spacing}, ${y})`}>
          {item.type === 'line' && (
            <line x1="0" y1="8" x2="20" y2="8" stroke={item.color} strokeWidth="2" strokeDasharray={item.dashArray} />
          )}
          {item.type === 'dash' && (
            <line x1="0" y1="8" x2="20" y2="8" stroke={item.color} strokeWidth="1.5" strokeDasharray={item.dashArray || '4 4'} />
          )}
          {item.type === 'dot' && (
            <circle cx="10" cy="8" r="4" fill={item.color} stroke={CHART_COLORS.white} strokeWidth="1.5" />
          )}
          {item.type === 'bar' && (
            <rect x="0" y="4" width="20" height="8" rx={2} fill={item.color} fillOpacity="0.85" />
          )}
          <text x="26" y="12">{item.label}</text>
        </g>
      ))}
    </g>
  );
}