/**
 * Ölçüt - Paylaşılan Sözleşme Tipleri
 * Packages: contracts
 */

export interface InputSpec {
  role: 'data' | 'grouping' | 'weight' | 'covariate';
  name_tr: string;
  types?: ('numeric' | 'categorical' | 'datetime')[];
  required?: boolean;
  multiple?: boolean;
}

export interface OptionSpec {
  key: string;
  label_tr: string;
  type: 'bool' | 'number' | 'enum' | 'column';
  default?: boolean | number | string;
  choices?: string[];
}

export interface PreconditionSpec {
  id: string;
  check: string;
  severity: 'error' | 'warning' | 'info';
}

export interface AssumptionSpec {
  id: string;
  name_tr: string;
  method: string;
  thresholds: Record<string, unknown>;
  message_tr: string;
  remedy_tr: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
}

export interface ComputeSpec {
  function: string;
  params?: Record<string, unknown>;
}

export interface OutputSpec {
  tables?: unknown[];
  scalars?: unknown[];
  graphs?: unknown[];
}

export interface GraphSpec {
  [key: string]: unknown;
}

export interface AnalysisSpec {
  id: string;
  name_tr: string;
  name_en: string;
  category: 'basic' | 'anova' | 'regression' | 'spc' | 'capability' | 'nonparam' | 'table' | 'power';
  description_tr: string;
  inputs?: InputSpec[];
  options?: OptionSpec[];
  preconditions?: PreconditionSpec[];
  compute?: ComputeSpec;
  assumptions?: AssumptionSpec[];
  outputs?: OutputSpec;
  narrative_slots?: string[];
  graph_spec?: GraphSpec;
}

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