'use client';

import { ControlChart, type ControlChartProps } from './ControlChart';
import { Histogram, type HistogramProps } from './Histogram';
import { ParetoChart, type ParetoChartProps } from './ParetoChart';
import { ScatterPlot, type ScatterPlotProps } from './ScatterPlot';
import { QQPlot, type QQPlotProps } from './QQPlot';
import { TrendChart, type TrendChartProps } from './TrendChart';
import { BoxPlotChart, type BoxPlotChartProps } from './BoxPlotChart';
import { GageComponentsChart, type GageComponentsChartProps } from './GageComponentsChart';
import { GageInteractionChart, type GageInteractionChartProps } from './GageInteractionChart';
import { GageOperatorXbarChart, GageOperatorRChart, type GageOperatorXbarChartProps, type GageOperatorRChartProps } from './GageOperatorCharts';
import { ResidualFittedChart, type ResidualFittedChartProps } from './ResidualFittedChart';
import { ResidualOrderChart, type ResidualOrderChartProps } from './ResidualOrderChart';

export interface ChartGraph {
  id: string;
  type: string;
  title_tr?: string;
  spec: unknown;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isNumberArray(value: unknown): value is number[] {
  return Array.isArray(value) && value.every((item) => typeof item === 'number');
}

// Değişken limit serileri: JSON üzerinden null gelebilir (motor NaN/inf → null).
function isNullableNumberArray(value: unknown): value is Array<number | null> {
  return (
    Array.isArray(value) &&
    value.every((item) => typeof item === 'number' || item === null)
  );
}

function hasOnlyNumbers(value: unknown): boolean {
  return (
    isRecord(value) &&
    Object.values(value).every(
      (item) => item === undefined || item === null || typeof item === 'number',
    )
  );
}

function isControlChartSpec(value: unknown): value is ControlChartProps['spec'] {
  if (!isRecord(value)) return false;
  if (!isNumberArray(value.series)) return false;
  if (typeof value.center !== 'number') return false;
  if (typeof value.ucl !== 'number') return false;
  if (typeof value.lcl !== 'number') return false;
  if (value.x_labels !== undefined) {
    if (!Array.isArray(value.x_labels) || !value.x_labels.every((item) => typeof item === 'string')) {
      return false;
    }
  }
  if (value.sigma !== undefined && typeof value.sigma !== 'number') return false;
  if (value.cl_series !== undefined && !isNullableNumberArray(value.cl_series)) return false;
  if (value.ucl_series !== undefined && !isNullableNumberArray(value.ucl_series)) return false;
  if (value.lcl_series !== undefined && !isNullableNumberArray(value.lcl_series)) return false;
  if (value.spec_limits !== undefined && !hasOnlyNumbers(value.spec_limits)) return false;
  if (value.zones !== undefined && !hasOnlyNumbers(value.zones)) return false;
  if (value.violations !== undefined) {
    if (
      !Array.isArray(value.violations) ||
      !value.violations.every(
        (item) =>
          isRecord(item) &&
          typeof item.index === 'number' &&
          typeof item.rule === 'number' &&
          (typeof item.label_tr === 'string' || item.label_tr === undefined),
      )
    ) {
      return false;
    }
  }
  return true;
}

function isHistogramSpec(value: unknown): value is HistogramProps['spec'] {
  if (!isRecord(value)) return false;
  if (
    !Array.isArray(value.bins) ||
    !value.bins.every(
      (item) =>
        isRecord(item) &&
        typeof item.x0 === 'number' &&
        typeof item.x1 === 'number' &&
        typeof item.count === 'number',
    )
  ) {
    return false;
  }
  if (value.spec_limits !== undefined && !hasOnlyNumbers(value.spec_limits)) return false;
  if (value.normal_curve !== undefined && value.normal_curve !== null) {
    if (
      !Array.isArray(value.normal_curve) ||
      !value.normal_curve.every(
        (item) =>
          isRecord(item) && typeof item.x === 'number' && typeof item.y === 'number',
      )
    ) {
      return false;
    }
  }
  return true;
}

// Pareto — motor sözleşmesi: bars[{category, count}], cumulative_line[{category,
// cum_percent}] (opsiyonel), threshold_line (opsiyonel sayı).
function isParetoSpec(value: unknown): value is ParetoChartProps['spec'] {
  if (!isRecord(value) || !Array.isArray(value.bars)) return false;
  if (
    !value.bars.every(
      (item) =>
        isRecord(item) &&
        typeof item.category === 'string' &&
        typeof item.count === 'number',
    )
  ) {
    return false;
  }
  if (value.cumulative_line !== undefined) {
    if (
      !Array.isArray(value.cumulative_line) ||
      !value.cumulative_line.every(
        (item) =>
          isRecord(item) &&
          typeof item.category === 'string' &&
          typeof item.cum_percent === 'number',
      )
    ) {
      return false;
    }
  }
  if (value.threshold_line !== undefined && typeof value.threshold_line !== 'number') {
    return false;
  }
  return true;
}

function isScatterSpec(value: unknown): value is ScatterPlotProps['spec'] {
  if (!isRecord(value) || !Array.isArray(value.points)) return false;
  if (
    !value.points.every(
      (item) =>
        isRecord(item) &&
        typeof item.x === 'number' &&
        typeof item.y === 'number' &&
        (item.label === undefined || typeof item.label === 'string'),
    )
  ) {
    return false;
  }
  if (value.fit_line !== undefined) {
    if (
      !isRecord(value.fit_line) ||
      typeof value.fit_line.slope !== 'number' ||
      typeof value.fit_line.intercept !== 'number' ||
      (value.fit_line.r2 !== undefined && typeof value.fit_line.r2 !== 'number')
    ) {
      return false;
    }
  }
  return true;
}

function isGageComponentsSpec(value: unknown): value is GageComponentsChartProps['spec'] {
  if (!isRecord(value) || !Array.isArray(value.components)) return false;
  return value.components.every(
    (item) =>
      isRecord(item) &&
      typeof item.name_tr === 'string' &&
      typeof item.pct_sv === 'number' &&
      (item.kind === 'grr' || item.kind === 'part' || item.kind === 'ev' || item.kind === 'av' || item.kind === 'total'),
  );
}

function isGageInteractionSpec(value: unknown): value is GageInteractionChartProps['spec'] {
  if (!isRecord(value)) return false;
  if (!Array.isArray(value.parts) || !value.parts.every((item) => typeof item === 'string')) return false;
  if (!Array.isArray(value.operators)) return false;
  if (!value.operators.every(
    (item) =>
      isRecord(item) &&
      typeof item.name === 'string' &&
      Array.isArray(item.means) &&
      item.means.every((m) => typeof m === 'number')
  )) return false;
  if (typeof value.overall_mean !== 'number') return false;
  return true;
}

function isGageOperatorXbarSpec(value: unknown): value is GageOperatorXbarChartProps['spec'] {
  if (!isRecord(value) || !Array.isArray(value.operators)) return false;
  return value.operators.every(
    (item) =>
      isRecord(item) &&
      typeof item.name === 'string' &&
      Array.isArray(item.points) &&
      item.points.every(
        (p) => isRecord(p) && typeof p.x === 'string' && typeof p.y === 'number'
      ) &&
      typeof item.center === 'number' &&
      typeof item.ucl === 'number' &&
      typeof item.lcl === 'number'
  );
}

function isGageOperatorRSpec(value: unknown): value is GageOperatorRChartProps['spec'] {
  return isGageOperatorXbarSpec(value); // Same structure
}

// {x, y} sayısal nokta dizisi — regresyon artık grafiklerinin ortak alanı.
function isXyPointArray(value: unknown): value is Array<{ x: number; y: number }> {
  return (
    Array.isArray(value) &&
    value.every(
      (item) => isRecord(item) && typeof item.x === 'number' && typeof item.y === 'number',
    )
  );
}

// Regresyon artık grafikleri — motor sözleşmesi (basic/regression.py):
// residual_fitted {fitted:[{x,y}], ref_line}, residual_order {points:[{x,y}],
// ref_line}. ref_line guard'da zorunlu tutulmaz; eksikse render 0'a düşer.
function isResidualFittedSpec(value: unknown): value is ResidualFittedChartProps['spec'] {
  return isRecord(value) && isXyPointArray(value.fitted);
}

function isResidualOrderSpec(value: unknown): value is ResidualOrderChartProps['spec'] {
  return isRecord(value) && isXyPointArray(value.points);
}

function InvalidGraph({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-warning bg-amber-50 p-4 text-sm text-amber-900">
      {message}
    </div>
  );
}

export function ChartRenderer({ graph }: { graph: ChartGraph }) {
  switch (graph.type) {
    case 'control_chart':
      return isControlChartSpec(graph.spec) ? (
        <ControlChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Kontrol kartı verisi geçersiz." />
      );
    case 'histogram':
      return isHistogramSpec(graph.spec) ? (
        <Histogram spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Histogram verisi geçersiz." />
      );
    case 'pareto':
      return isParetoSpec(graph.spec) ? (
        <ParetoChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Pareto grafiği verisi geçersiz." />
      );
    case 'scatter':
      return isScatterSpec(graph.spec) ? (
        <ScatterPlot spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Dağılım grafiği verisi geçersiz." />
      );
    case 'qq_plot':
      return (
        <QQPlot spec={graph.spec as QQPlotProps['spec']} height={600} title={graph.title_tr} />
      );
    case 'trend':
      return (
        <TrendChart spec={graph.spec as TrendChartProps['spec']} height={600} title={graph.title_tr} />
      );
    case 'boxplot':
      return (
        <BoxPlotChart spec={graph.spec as BoxPlotChartProps['spec']} height={600} title={graph.title_tr} />
      );
    case 'gage_components':
      return isGageComponentsSpec(graph.spec) ? (
        <GageComponentsChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Gage R&R bileşen grafiği verisi geçersiz." />
      );
    case 'gage_interaction':
      return isGageInteractionSpec(graph.spec) ? (
        <GageInteractionChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Gage R&R etkileşim grafiği verisi geçersiz." />
      );
    case 'gage_operator_xbar':
      return isGageOperatorXbarSpec(graph.spec) ? (
        <GageOperatorXbarChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Gage R&R operatör X̄ kartı verisi geçersiz." />
      );
    case 'gage_operator_r':
      return isGageOperatorRSpec(graph.spec) ? (
        <GageOperatorRChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Gage R&R operatör R kartı verisi geçersiz." />
      );
    case 'residual_fitted':
      return isResidualFittedSpec(graph.spec) ? (
        <ResidualFittedChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Artık grafiği verisi geçersiz." />
      );
    case 'residual_order':
      return isResidualOrderSpec(graph.spec) ? (
        <ResidualOrderChart spec={graph.spec} title={graph.title_tr} />
      ) : (
        <InvalidGraph message="Artık sıra grafiği verisi geçersiz." />
      );
    default:
      return <InvalidGraph message={`Desteklenmeyen grafik türü: ${graph.type}`} />;
  }
}
