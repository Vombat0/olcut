/**
 * Ölçüt - AnalysisSpec Tip Tanımı
 * JSON Schema: packages/contracts/AnalysisSpec.json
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