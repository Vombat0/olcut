/* eslint-disable @typescript-eslint/no-explicit-any */

import { getTransport } from './transport';

export const COMPUTE_API_URL = process.env.COMPUTE_API_URL || 'http://localhost:8000';
const BASE = '/api/compute';

export class ApiError extends Error {
  readonly code: string;
  readonly messageTr: string;
  readonly status: number;

  constructor({ code, messageTr, status }: { code: string; messageTr: string; status: number }) {
    super(messageTr);
    this.name = 'ApiError';
    this.code = code;
    this.messageTr = messageTr;
    this.status = status;
  }
}

export interface ColumnInfo {
  name: string;
  dtype: 'numeric' | 'categorical' | 'datetime' | 'boolean' | 'empty';
  index: number;
  missing_count: number;
  unique_count: number;
  confidence: number;
  stats: any;
}

export interface Preview {
  rows: string[][];
  truncated: boolean;
}

export interface DatasetUpload {
  dataset_id: string;
  source_name: string;
  row_count: number;
  column_count: number;
  columns: ColumnInfo[];
  preview: Preview;
  warnings: string[];
}

export interface AnalysisCatalogItem {
  id: string;
  name_tr: string;
  description_tr: string;
  requires: string[];
  optional: string[];
}

export interface AnalysisCatalogCategory {
  id: string;
  name_tr: string;
  analyses: AnalysisCatalogItem[];
}

export interface AnalysisCatalog {
  categories: AnalysisCatalogCategory[];
}

export interface AnalysisRequest {
  dataset_id: string;
  analysis_id: string;
  params: {
    value_column?: string;
    group_column?: string;
    subgroup_size?: number;
    usl?: number;
    lsl?: number;
    target?: number;
    rules?: string;
    stage_column?: string;
    alpha?: number;
    // Nitel kontrol kartları (P/NP/C/U) ve Pareto — motor katalog sözleşmesi
    defectives_column?: string;
    sample_sizes_column?: string;
    defects_column?: string;
    category_column?: string;
    value_field?: 'count' | 'cost';
    pareto_threshold?: number;
    combine_others_threshold?: number;
    // Regresyon — motor katalog sözleşmesi (predictor_columns virgül ayraçlı)
    response_column?: string;
    predictor_columns?: string;
    [key: string]: any;
  };
}

export interface Violation {
  index: number;
  rule: number;
  label_tr: string;
}

export interface SpecLimits {
  usl?: number;
  lsl?: number;
  target?: number;
}

// Değişken alt grup boyutlu kartlarda (P/U; değişken n'de NP/X̄) her noktanın
// kendi kontrol limiti vardır — motor bu dizileri EK alan olarak taşır.
// JSON üzerinden null gelebilir (motor NaN/inf → null çevirir).
export type LimitSeries = Array<number | null>;

export interface ControlChartSpec {
  series: number[];
  x_labels: string[];
  center: number;
  ucl: number;
  lcl: number;
  sigma: number;
  cl_series?: LimitSeries;
  ucl_series?: LimitSeries;
  lcl_series?: LimitSeries;
  spec_limits?: SpecLimits;
  violations?: Violation[];
  zones?: { [key: string]: number };
}

export interface HistogramBin {
  x0: number;
  x1: number;
  count: number;
}

export interface HistogramSpec {
  bins: HistogramBin[];
  spec_limits?: SpecLimits;
  normal_curve?: { x: number; y: number }[];
}

// Pareto — motor sözleşmesi (analyses/spc/pareto.py): bars azalan sırada,
// cumulative_line aynı uzunlukta, threshold_line vital few eşiği (%).
export interface ParetoBar {
  category: string;
  count: number;
  percent?: number;
}

export interface ParetoCumulativePoint {
  category: string;
  cum_percent: number;
}

export interface ParetoSpec {
  bars: ParetoBar[];
  cumulative_line?: ParetoCumulativePoint[];
  threshold_line?: number;
}

export interface FitLine {
  slope: number;
  intercept: number;
  r2: number;
}

export interface ScatterPoint {
  x: number;
  y: number;
  label?: string;
}

export interface ScatterSpec {
  points: ScatterPoint[];
  fit_line?: FitLine;
}

export interface GraphSpec {
  series?: number[];
  x_labels?: string[];
  center?: number;
  ucl?: number;
  lcl?: number;
  sigma?: number;
  cl_series?: LimitSeries;
  ucl_series?: LimitSeries;
  lcl_series?: LimitSeries;
  spec_limits?: SpecLimits;
  violations?: Violation[];
  zones?: { [key: string]: number };
  bins?: HistogramBin[];
  normal_curve?: { x: number; y: number }[];
  bars?: ParetoBar[];
  cumulative_line?: ParetoCumulativePoint[];
  threshold_line?: number;
  points?: ScatterPoint[];
  fit_line?: FitLine;
}

export interface GageComponentsSpec {
  components: Array<{
    name_tr: string;
    pct_sv: number;
    kind: 'grr' | 'part' | 'ev' | 'av' | 'total';
  }>;
}

export interface GageInteractionSpec {
  parts: string[];
  operators: Array<{
    name: string;
    means: number[];
  }>;
  overall_mean: number;
}

export interface GageOperatorXbarSpec {
  operators: Array<{
    name: string;
    points: Array<{ x: string; y: number }>;
    center: number;
    ucl: number;
    lcl: number;
  }>;
}

export interface GageOperatorRSpec {
  operators: Array<{
    name: string;
    points: Array<{ x: string; y: number }>;
    center: number;
    ucl: number;
    lcl: number;
  }>;
}

// Regresyon artık grafikleri — motor sözleşmesi (analyses/basic/regression.py):
// residual_fitted {fitted:[{x,y}], ref_line}, residual_order {points:[{x,y}],
// ref_line}. ref_line motor tarafından her zaman 0'dır (sıfır çizgisi).
export interface ResidualFittedSpec {
  fitted: Array<{ x: number; y: number }>;
  ref_line: number;
}

export interface ResidualOrderSpec {
  points: Array<{ x: number; y: number }>;
  ref_line: number;
}

export interface Graph {
  id: string;
  type:
    | 'control_chart'
    | 'histogram'
    | 'pareto'
    | 'scatter'
    | 'gage_components'
    | 'gage_interaction'
    | 'gage_operator_xbar'
    | 'gage_operator_r'
    | 'residual_fitted'
    | 'residual_order';
  title_tr: string;
  spec: GraphSpec | GageComponentsSpec | GageInteractionSpec | GageOperatorXbarSpec | GageOperatorRSpec | ResidualFittedSpec | ResidualOrderSpec;
}

export interface CheckEvidence {
  test?: string;
  stat?: number;
  p?: number;
  [key: string]: any;
}

export interface Check {
  check: string;
  status: 'pass' | 'warn' | 'fail' | 'na';
  evidence: CheckEvidence;
  message_tr: string;
  remedy_tr: string;
  weight: number;
}

export interface Counts {
  pass: number;
  warn: number;
  fail: number;
  na: number;
}

export interface ReportCard {
  status: 'ok' | 'caution' | 'risk' | 'na';
  score: number;
  summary_tr: string;
  counts: Counts;
}

export interface Decision {
  decision: string;
  decision_tr: string;
  icon: string;
  color: string;
  recommended_actions: string[];
}

export interface TableColumn {
  key?: string;
  name?: string;
  label_tr?: string;
  label?: string;
  type?: string;
  format?: string;
}

export interface Table {
  id: string;
  title_tr: string;
  columns: TableColumn[];
  rows: Record<string, unknown>[];
}

export interface AnalysisResult {
  run_id: string;
  analysis_id: string;
  status: string;
  executed_at: string;
  graphs: Graph[];
  checks: Check[];
  report_card: ReportCard;
  decision: Decision | null;
  tables: Table[];
  scalars: Record<string, { value: number; label_tr?: string; format?: string }>;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  analyses: number;
}

// Transport abstraction: client-side uses getTransport(), server-side uses direct fetch
function getBaseTransport(): ((input: RequestInfo, init: RequestInit) => Promise<Response>) {
  if (typeof window !== 'undefined') {
    // Client: use the configured transport (can be overridden via __OLCUT_TRANSPORT__)
    const transport = getTransport();
    return (input: RequestInfo, init: RequestInit): Promise<Response> => transport(input, init);
  }
  // Server: input zaten BASE ('/api/compute') dahil — doğrudan proxy'ye git
  return async (input: RequestInfo, init: RequestInit): Promise<Response> => {
    return fetch(typeof input === 'string' ? input : String(input), init);
  };
}

async function request<T>(
  input: RequestInfo | URL,
  init: RequestInit
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 300_000);

  // duplex: 'half' is only valid for requests with a body (POST, PUT, PATCH)
  const hasBody = init.body !== undefined && init.body !== null;
  const fetchInit = {
    ...init,
    signal: controller.signal,
    ...(hasBody ? { duplex: 'half' as const } : {}),
  };

  // URL'yi string'e çevirerek RequestInfo yapılandırması
  const normalizedInput = typeof input === 'string' ? input : String(input);

  try {
    const transport = getBaseTransport();
    const response = await transport(normalizedInput, fetchInit as any);
    clearTimeout(timeoutId);
    return handleResponse<T>(response);
  } catch (error) {
    clearTimeout(timeoutId);

    if (error instanceof ApiError) {
      throw error;
    }

    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ApiError({
        code: 'COMPUTE_UNAVAILABLE',
        messageTr: 'Hesaplama servisine ulaşılamadı. Servisin çalıştığını kontrol edin.',
        status: 504,
      });
    }

    if ((error as any)?.code === 'ECONNREFUSED' || (error as any)?.message?.includes('fetch')) {
      throw new ApiError({
        code: 'COMPUTE_UNAVAILABLE',
        messageTr: 'Hesaplama servisine ulaşılamadı. Servisin çalıştığını kontrol edin.',
        status: 503,
      });
    }

    throw new ApiError({
      code: 'UNKNOWN_ERROR',
      messageTr: 'Beklenmeyen bir ağ hatası oluştu.',
      status: 0,
    });
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get('content-type') || '';

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let messageTr = 'Bir hata oluştu.';

    if (contentType.includes('application/json')) {
      try {
        const body = await response.json();
        code = (body as any)?.error?.code ?? code;
        messageTr = (body as any)?.error?.message_tr ?? messageTr;
      } catch {
        // body okunamadı, varsayılan değerler kullanılır
      }
    } else {
      try {
        messageTr = await response.text();
      } catch {
        // yoksay
      }
    }

    throw new ApiError({ code, messageTr, status: response.status });
  }

  if (response.status === 204) {
    return undefined as T;
  }

  if (contentType.includes('application/json')) {
    return response.json();
  }

  const text = await response.text();
  return text as unknown as T;
}

export async function uploadDataset(file: File): Promise<DatasetUpload> {
  const formData = new FormData();
  formData.append('file', file);

  return request<DatasetUpload>(`${BASE}/datasets`, {
    method: 'POST',
    body: formData,
  });
}

export async function getCatalog(): Promise<AnalysisCatalog> {
  return request<AnalysisCatalog>(`${BASE}/analyses/catalog`, {
    method: 'GET',
  });
}

export async function runAnalysis(req: AnalysisRequest): Promise<AnalysisResult> {
  return request<AnalysisResult>(`${BASE}/analyses`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
}

export async function getDataset(id: string): Promise<DatasetUpload> {
  return request<DatasetUpload>(`${BASE}/datasets/${encodeURIComponent(id)}`, {
    method: 'GET',
  });
}

export async function getAnalysis(runId: string): Promise<AnalysisResult> {
  return request<AnalysisResult>(`${BASE}/analyses/${encodeURIComponent(runId)}`, {
    method: 'GET',
  });
}

export async function deleteDataset(id: string): Promise<void> {
  return request<void>(`${BASE}/datasets/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
}

export async function getHealth(): Promise<HealthResponse> {
  // Browser + HF_STATIC: transport üzerinden /health (COMPUTE_API_URL'e gitmesin)
  // Server-side veya normal mod: direct fetch
  const isHfStaticBrowser = typeof window !== 'undefined' && process.env.NEXT_PUBLIC_HF_STATIC === '1';

  if (isHfStaticBrowser) {
    // Transport abstraction kullan (pyodide bridge veya normal /api/compute proxy)
    const transport = getBaseTransport();
    const response = await transport('/health', { method: 'GET' });
    const contentType = response.headers.get('content-type') || '';
    if (response.ok) {
      if (contentType.includes('application/json')) {
        return response.json();
      }
      // Fallback: text response, parse as JSON
      const text = await response.text();
      return JSON.parse(text) as HealthResponse;
    }
    throw new Error('Health check failed');
  }

  // Server-side: direct fetch
  return fetch(`${COMPUTE_API_URL.replace(/\/$/, '')}/health`, {
    method: 'GET',
  }).then((r) => {
    const contentType = r.headers.get('content-type') || '';
    if (r.ok) {
      if (contentType.includes('application/json')) {
        return r.json();
      }
      return r.text();
    }
    throw new Error('Health check failed');
  });
}