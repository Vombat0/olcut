export interface ChartScale {
  x: (i: number) => number;
  y: (v: number) => number;
  invertY: (py: number) => number;
}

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
