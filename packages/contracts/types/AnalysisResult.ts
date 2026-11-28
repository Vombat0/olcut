/**
 * Ölçüt - AnalysisResult Tip Tanımı
 * JSON Schema: packages/contracts/AnalysisResult.json
 */

export interface TableColumn {
  key: string;
  label_tr: string;
  type: string;
  format?: string;
}

export interface TableRow {
  [key: string]: unknown;
}

export interface TableResult {
  id: string;
  title_tr: string;
  columns: TableColumn[];
  rows: TableRow[];
}

export interface ScalarResult {
  value: number;
  label_tr: string;
  format?: string;
}

export interface CheckResult {
  check: string;
  status: 'pass' | 'warn' | 'fail' | 'na';
  evidence?: Record<string, unknown>;
  message_tr: string;
  remedy_tr?: string;
  weight?: number;
}

export interface ReportCard {
  status: 'ok' | 'caution' | 'risk';
  score: number;
  summary_tr: string;
}

export interface NarrativeResult {
  template_id: string;
  paragraphs_tr: string[];
  params: Record<string, unknown>;
}

export interface GraphSpec {
  [key: string]: unknown;
}

export interface GraphResult {
  id: string;
  type: string;
  spec: GraphSpec;
}

export interface Provenance {
  engine_version: string;
  dataset_rows?: number;
  dataset_cols?: number;
  notes?: string;
}

export interface AnalysisResult {
  analysis_id: string;
  spec_version: string;
  executed_at: string;
  inputs_hash: string;
  status: 'ok' | 'warning' | 'error';
  tables?: TableResult[];
  scalars?: Record<string, ScalarResult>;
  checks?: CheckResult[];
  report_card?: ReportCard;
  narrative?: NarrativeResult;
  graphs?: GraphResult[];
  warnings?: string[];
  provenance?: Provenance;
}