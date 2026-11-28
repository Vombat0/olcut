const numberFormatters = new Map<number, Intl.NumberFormat>();

function getNumberFormatter(decimals: number): Intl.NumberFormat {
  const cached = numberFormatters.get(decimals);
  if (cached) return cached;

  const formatter = new Intl.NumberFormat('tr-TR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
  numberFormatters.set(decimals, formatter);
  return formatter;
}

function defaultDecimals(value: number): number {
  const magnitude = Math.abs(value);

  if (magnitude >= 1000) {
    // Ondalıklı binlik değerlerde örnekte istenen iki ondalık korunur.
    return Number.isInteger(value) ? 0 : 2;
  }
  if (magnitude >= 100) return 1;
  if (magnitude >= 1) return 2;
  return 4;
}

export function formatNumber(
  value: number | null | undefined,
  decimals?: number,
): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return '—';
  }

  const fractionDigits =
    decimals === undefined || !Number.isFinite(decimals)
      ? defaultDecimals(value)
      : Math.min(100, Math.max(0, Math.trunc(decimals)));

  return getNumberFormatter(fractionDigits).format(value);
}

export function formatP(p: number | null | undefined): string {
  if (p === null || p === undefined || !Number.isFinite(p)) return '—';
  if (p < 0.001) return 'p < 0,001';
  return `p = ${formatNumber(p, 3)}`;
}

export function formatPercent(value: number, decimals?: number): string {
  if (!Number.isFinite(value)) return '—';
  return `${formatNumber(value, decimals ?? 1)}%`;
}

export function formatSigma(value: number): string {
  if (!Number.isFinite(value)) return '—';
  return `${formatNumber(value, 2)}σ`;
}
