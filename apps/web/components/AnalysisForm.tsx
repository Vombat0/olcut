'use client';

import { useCallback, useState } from 'react';

import {
  AnalysisCatalog,
  AnalysisCatalogCategory,
  AnalysisCatalogItem,
  AnalysisRequest,
  ColumnInfo,
} from '@/lib/api';

interface AnalysisFormProps {
  datasetId: string;
  catalog: AnalysisCatalog;
  columns?: ColumnInfo[];
  onRun: (req: AnalysisRequest) => void;
  isRunning: boolean;
  error: string | null;
}

interface AnalysisFormState {
  selectedCategoryId: string | null;
  selectedAnalysisId: string | null;
  valueColumn: string | null;
  groupColumn: string | null;
  partColumn: string | null;
  operatorColumn: string | null;
  subgroupSize: string;
  usl: string;
  lsl: string;
  target: string;
  method: string;
  tolerance: string;
  // Nitel kontrol kartları (P/NP/C/U) ve Pareto
  defectivesColumn: string | null;
  sampleSizesColumn: string | null;
  defectsColumn: string | null;
  categoryColumn: string | null;
  valueField: 'count' | 'cost';
  paretoThreshold: string;
  combineOthersThreshold: string;
  // Regresyon — yanıt + çoklu yordayıcı seçimi
  responseColumn: string | null;
  predictorColumns: string[];
}

function requiredParams(analysis: AnalysisCatalogItem): string[] {
  return analysis.requires;
}

function optionalParams(analysis: AnalysisCatalogItem): string[] {
  return analysis.optional;
}

function isNumericColumn(column: { dtype: string; name: string }): boolean {
  return column.dtype === 'numeric';
}

function isCategoricalOrBooleanColumn(
  column: ColumnInfo
): boolean {
  return column.dtype === 'categorical' || column.dtype === 'boolean';
}

function needsSubgroupSize(analysisId: string): boolean {
  return (
    analysisId === 'xbar_r_chart' ||
    analysisId === 'xbar_s_chart' ||
    analysisId === 'quality_dashboard'
  );
}

function needsSpecLimits(analysisId: string): boolean {
  return analysisId === 'capability' || analysisId === 'quality_dashboard';
}

function isGageRR(analysisId: string): boolean {
  return analysisId === 'gage_rr';
}

function needsPartOperatorColumns(analysisId: string): boolean {
  return isGageRR(analysisId);
}

function needsMethodSelect(analysisId: string): boolean {
  return isGageRR(analysisId);
}

function needsTolerance(analysisId: string): boolean {
  return isGageRR(analysisId);
}

export function AnalysisForm({
  datasetId,
  catalog,
  columns,
  onRun,
  isRunning,
  error,
}: AnalysisFormProps) {
  const [state, setState] = useState<AnalysisFormState>({
    selectedCategoryId: null,
    selectedAnalysisId: null,
    valueColumn: null,
    groupColumn: null,
    partColumn: null,
    operatorColumn: null,
    subgroupSize: '1',
    usl: '',
    lsl: '',
    target: '',
    method: 'anova',
    tolerance: '',
    defectivesColumn: null,
    sampleSizesColumn: null,
    defectsColumn: null,
    categoryColumn: null,
    valueField: 'count',
    paretoThreshold: '',
    combineOthersThreshold: '',
    responseColumn: null,
    predictorColumns: [],
  });

  // Değer kolonu: veri setindeki sayısal kolonlardan gelir.
  const numericColumns: ColumnInfo[] = columns?.filter(
    (c) => c.dtype === 'numeric'
  ) ?? [];
  const groupColumns: ColumnInfo[] = columns?.filter(
    (c) => c.dtype === 'categorical' || c.dtype === 'boolean'
  ) ?? [];
  const categoricalColumns: ColumnInfo[] = columns?.filter(
    (c) => c.dtype === 'categorical' || c.dtype === 'boolean'
  ) ?? [];

  const categories: AnalysisCatalogCategory[] = catalog.categories;

  const selectedCategory =
    state.selectedCategoryId !== null
      ? categories.find((c) => c.id === state.selectedCategoryId) ?? null
      : null;

  const selectedAnalysis =
    state.selectedAnalysisId !== null && selectedCategory
      ? selectedCategory.analyses.find((a) => a.id === state.selectedAnalysisId) ?? null
      : null;

  const showSubgroupSize = needsSubgroupSize(state.selectedAnalysisId ?? '');
  const showSpecLimits = needsSpecLimits(state.selectedAnalysisId ?? '');

  const selectedAnalysisItem =
    state.selectedAnalysisId !== null &&
    selectedCategory !== null
      ? selectedCategory.analyses.find(
          (a) => a.id === state.selectedAnalysisId
        ) ?? null
      : null;

  const requiresGroupColumn =
    selectedAnalysisItem?.requires?.includes('group_column') ?? false;
  // Motor kataloğundaki requires listesi form alanlarını belirler
  const requiresValueColumn =
    selectedAnalysisItem?.requires?.includes('value_column') ?? false;
  const requiresDefectivesColumn =
    selectedAnalysisItem?.requires?.includes('defectives_column') ?? false;
  const requiresSampleSizesColumn =
    selectedAnalysisItem?.requires?.includes('sample_sizes_column') ?? false;
  const requiresDefectsColumn =
    selectedAnalysisItem?.requires?.includes('defects_column') ?? false;
  const requiresCategoryColumn =
    selectedAnalysisItem?.requires?.includes('category_column') ?? false;
  // Regresyon — motor katalog sözleşmesi: response_column + predictor_columns
  const requiresResponseColumn =
    selectedAnalysisItem?.requires?.includes('response_column') ?? false;
  const requiresPredictorColumns =
    selectedAnalysisItem?.requires?.includes('predictor_columns') ?? false;
  const isParetoAnalysis = state.selectedAnalysisId === 'pareto';

  const isTwoSampleT = selectedAnalysisItem?.id === 'two_sample_t';
  const isOneWayANOVA = selectedAnalysisItem?.id === 'one_way_anova';
  const isGageRRAnalysis = isGageRR(state.selectedAnalysisId ?? '');

  const hasEqualVarOption =
    isTwoSampleT && selectedAnalysisItem?.optional?.includes('equal_var');
  const hasPosthocOption =
    isOneWayANOVA && selectedAnalysisItem?.optional?.includes('posthoc');

  const showPartOperatorColumns = needsPartOperatorColumns(state.selectedAnalysisId ?? '');
  const showMethodSelect = needsMethodSelect(state.selectedAnalysisId ?? '');
  const showTolerance = needsTolerance(state.selectedAnalysisId ?? '');

  // Zorunlu param → form durumu karşılığı (katalog requires listesi üzerinden)
  const isParamSatisfied = (param: string): boolean => {
    switch (param) {
      case 'value_column':
        return !!state.valueColumn;
      case 'group_column':
        return !!state.groupColumn;
      case 'part_column':
        return !!state.partColumn;
      case 'operator_column':
        return !!state.operatorColumn;
      case 'defectives_column':
        return !!state.defectivesColumn;
      case 'sample_sizes_column':
        return !!state.sampleSizesColumn;
      case 'defects_column':
        return !!state.defectsColumn;
      case 'category_column':
        return !!state.categoryColumn;
      case 'response_column':
        return !!state.responseColumn;
      case 'predictor_columns':
        return state.predictorColumns.length > 0;
      case 'subgroup_size':
        return parseInt(state.subgroupSize, 10) > 0;
      default:
        return true;
    }
  };

  // Aynı kolon hem yanıt hem yordayıcı seçilemez — istatistiksel olarak
  // anlamsızdır (kendi kendini tahmin); motor da anlamlı model üretmez.
  const responseInPredictors =
    !!state.responseColumn && state.predictorColumns.includes(state.responseColumn);

  const canRun =
    !!state.selectedAnalysisId &&
    (selectedAnalysisItem?.requires ?? []).every(isParamSatisfied) &&
    !responseInPredictors;

  const handleCategorySelect = useCallback(
    (categoryId: string) => {
      setState((prev) => ({
        ...prev,
        selectedCategoryId: categoryId,
        selectedAnalysisId: null,
        valueColumn: null,
        responseColumn: null,
        predictorColumns: [],
      }));
    },
    []
  );

  const handleAnalysisSelect = useCallback(
    (analysisId: string) => {
      setState((prev) => ({
        ...prev,
        selectedAnalysisId: analysisId,
        valueColumn: null,
        groupColumn: null,
        partColumn: null,
        operatorColumn: null,
        method: 'anova',
        tolerance: '',
        defectivesColumn: null,
        sampleSizesColumn: null,
        defectsColumn: null,
        categoryColumn: null,
        valueField: 'count',
        paretoThreshold: '',
        combineOthersThreshold: '',
        responseColumn: null,
        predictorColumns: [],
      }));
    },
    []
  );

  const handlePredictorToggle = useCallback((columnName: string) => {
    setState((prev) => ({
      ...prev,
      predictorColumns: prev.predictorColumns.includes(columnName)
        ? prev.predictorColumns.filter((name) => name !== columnName)
        : [...prev.predictorColumns, columnName],
    }));
  }, []);

  const handleValueColumnChange = useCallback(
    (value: string) => {
      setState((prev) => ({ ...prev, valueColumn: value }));
    },
    []
  );

  const handleSubgroupSizeChange = useCallback(
    (value: string) => {
      setState((prev) => ({ ...prev, subgroupSize: value }));
    },
    []
  );

  const handleSpecChange = useCallback(
    (field: 'usl' | 'lsl' | 'target', value: string) => {
      setState((prev) => ({ ...prev, [field]: value }));
    },
    []
  );

  const handleRun = useCallback(() => {
    if (!state.selectedAnalysisId) return;

    const params: AnalysisRequest['params'] = {};

    if (requiresValueColumn) {
      params.value_column = state.valueColumn ?? '';
    }

    if (requiresGroupColumn) {
      params.group_column = state.groupColumn ?? '';
    }

    if (isTwoSampleT && hasEqualVarOption) {
      params.equal_var = false; // varsayılan Welch
    }

    if (isOneWayANOVA && hasPosthocOption) {
      params.posthoc = 'tukey'; // varsayılan
    }

    if (showSubgroupSize) {
      params.subgroup_size = parseInt(state.subgroupSize, 10) || 1;
    }

    if (showSpecLimits) {
      if (state.usl !== '') params.usl = parseFloat(state.usl) || undefined;
      if (state.lsl !== '') params.lsl = parseFloat(state.lsl) || undefined;
      if (state.target !== '') params.target = parseFloat(state.target) || undefined;
    }

    if (isGageRRAnalysis) {
      params.part_column = state.partColumn ?? '';
      params.operator_column = state.operatorColumn ?? '';
      params.method = state.method;
      if (state.tolerance !== '') {
        params.tolerance = parseFloat(state.tolerance) || undefined;
      }
    }

    // Nitel kontrol kartları (P/NP/C/U)
    if (requiresDefectivesColumn) {
      params.defectives_column = state.defectivesColumn ?? '';
    }
    if (requiresSampleSizesColumn) {
      params.sample_sizes_column = state.sampleSizesColumn ?? '';
    }
    if (requiresDefectsColumn) {
      params.defects_column = state.defectsColumn ?? '';
    }

    // Regresyon — predictor_columns virgül ayraçlı string olarak gider
    if (requiresResponseColumn) {
      params.response_column = state.responseColumn ?? '';
    }
    if (requiresPredictorColumns) {
      params.predictor_columns = state.predictorColumns.join(',');
    }

    // Pareto — opsiyonel eşikler boşsa gönderilmez
    if (requiresCategoryColumn) {
      params.category_column = state.categoryColumn ?? '';
      params.value_field = state.valueField;
      if (state.paretoThreshold !== '') {
        params.pareto_threshold = parseFloat(state.paretoThreshold) || undefined;
      }
      if (state.combineOthersThreshold !== '') {
        params.combine_others_threshold =
          parseFloat(state.combineOthersThreshold) || undefined;
      }
    }

    const req: AnalysisRequest = {
      dataset_id: datasetId,
      analysis_id: state.selectedAnalysisId,
      params,
    };

    onRun(req);
  }, [
    datasetId,
    state.selectedAnalysisId,
    requiresValueColumn,
    state.valueColumn,
    requiresGroupColumn,
    state.groupColumn,
    isTwoSampleT,
    hasEqualVarOption,
    isOneWayANOVA,
    hasPosthocOption,
    showSubgroupSize,
    state.subgroupSize,
    showSpecLimits,
    state.usl,
    state.lsl,
    state.target,
    isGageRRAnalysis,
    state.partColumn,
    state.operatorColumn,
    state.method,
    state.tolerance,
    requiresDefectivesColumn,
    state.defectivesColumn,
    requiresSampleSizesColumn,
    state.sampleSizesColumn,
    requiresDefectsColumn,
    state.defectsColumn,
    requiresCategoryColumn,
    state.categoryColumn,
    state.valueField,
    state.paretoThreshold,
    state.combineOthersThreshold,
    requiresResponseColumn,
    state.responseColumn,
    requiresPredictorColumns,
    state.predictorColumns,
    onRun,
  ]);

  return (
    <section
      className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
      aria-labelledby="analiz-form-baslik"
    >
      <h2 id="analiz-form-baslik" className="text-lg font-semibold text-slate-900 mb-4">
        Analiz Seçimi
      </h2>

      {error && (
        <div className="error-box mb-4" role="alert" aria-live="assertive">
          {error}
        </div>
      )}

      <div className="space-y-4">
        {/* Kategori seçimi */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-2">
            Kategori
          </label>
          <div className="flex flex-wrap gap-2">
            {categories.map((category) => {
              const isActive = state.selectedCategoryId === category.id;
              return (
                <button
                  key={category.id}
                  onClick={() => handleCategorySelect(category.id)}
                  className={`px-3 py-2 rounded-lg text-sm border ${
                    isActive
                      ? 'bg-blue-600 border-blue-600 text-white'
                      : 'border-slate-200 text-slate-600 bg-white hover:bg-slate-50'
                  }`}
                >
                  {category.name_tr}
                </button>
              );
            })}
          </div>
        </div>

        {/* Analiz seçimi */}
        {selectedCategory && selectedCategory.analyses.length > 0 ? (
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Analiz
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {selectedCategory.analyses.map((analysis) => {
                const isActive = state.selectedAnalysisId === analysis.id;
                return (
                  <button
                    key={analysis.id}
                    onClick={() => handleAnalysisSelect(analysis.id)}
                    className={`flex flex-col items-start gap-1 p-3 rounded-lg border text-left transition-all ${
                      isActive
                        ? 'bg-blue-600 border-blue-600 text-white shadow-sm'
                        : 'border-slate-200 text-slate-700 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <span className="font-semibold">{analysis.name_tr}</span>
                    <span className="text-xs text-slate-400">{analysis.description_tr}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500 italic">Bu kategori için analiz bulunamadı.</p>
        )}

        {/* Değer kolonu — value_column gerektiren analizlerde (P/NP/C/U hariç) */}
        {requiresValueColumn || !selectedAnalysis ? (
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Değer Kolonu
            </label>
            <select
              value={state.valueColumn ?? ''}
              onChange={(e) => handleValueColumnChange(e.target.value)}
              disabled={!selectedAnalysis || isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !selectedAnalysis || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="değer kolunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {numericColumns.map((col) => (
                <option key={col.name} value={col.name}>
                  {col.name}
                </option>
              ))}
            </select>
            {!selectedAnalysis ? (
              <p className="mt-1 text-xs text-slate-500">
                Önce bir analiz seçin.
              </p>
            ) : numericColumns.length === 0 ? (
              <p className="mt-1 text-xs text-slate-500">
                Uygun sayısal kolon bulunamadı.
              </p>
            ) : null}
          </div>
        ) : null}

        {/* Yanıt Değişkeni (Regresyon) */}
        {requiresResponseColumn ? (
          <div>
            <label htmlFor="response-column" className="block text-sm font-medium text-slate-700 mb-2">
              Yanıt Değişkeni (sayısal)
            </label>
            <select
              id="response-column"
              value={state.responseColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, responseColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.responseColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="yanıt değişkeni kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {numericColumns.map((col) => (
                <option key={col.name} value={col.name}>
                  {col.name}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Tahmin edilecek sayısal sonuç kolonu (bağımlı değişken)
            </p>
          </div>
        ) : null}

        {/* Yordayıcı Değişkenler (Regresyon) — sayısal kolonlardan çoklu seçim */}
        {requiresPredictorColumns ? (
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Yordayıcı Değişkenler
            </label>
            <div
              className="max-h-40 overflow-y-auto rounded-lg border border-slate-300 bg-white p-2 space-y-0.5"
              role="group"
              aria-label="yordayıcı değişkenleri seçin"
            >
              {numericColumns.length > 0 ? (
                numericColumns.map((col) => {
                  const checked = state.predictorColumns.includes(col.name);
                  return (
                    <label
                      key={col.name}
                      className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-sm text-slate-900 hover:bg-slate-50"
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => handlePredictorToggle(col.name)}
                        disabled={isRunning}
                        className="h-4 w-4 rounded border-slate-300 text-blue-600 focus-visible:ring-2 focus-visible:ring-blue-500"
                        aria-label={`${col.name} yordayıcı değişkenini seç`}
                      />
                      <span className="truncate">{col.name}</span>
                    </label>
                  );
                })
              ) : (
                <p className="px-2 py-1 text-xs text-slate-500">
                  Uygun sayısal kolon bulunamadı.
                </p>
              )}
            </div>
            <p className="mt-1 text-xs text-slate-500">
              {state.predictorColumns.length > 0
                ? `${state.predictorColumns.length} değişken seçildi`
                : 'En az bir sayısal yordayıcı seçin'}
            </p>
            {responseInPredictors ? (
              <p className="mt-1 text-xs text-amber-600" role="note">
                Yanıt değişkeni yordayıcılar arasında seçilemez — aynı kolon hem
                yanıt hem yordayıcı olamaz.
              </p>
            ) : null}
          </div>
        ) : null}

        {/* Hatalı Birim Sayısı (P/NP kartı) */}
        {requiresDefectivesColumn ? (
          <div>
            <label htmlFor="defectives-column" className="block text-sm font-medium text-slate-700 mb-2">
              Hatalı Birim Sayısı
            </label>
            <select
              id="defectives-column"
              value={state.defectivesColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, defectivesColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.defectivesColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="hatalı birim sayısı kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {numericColumns.map((col) => (
                <option key={col.name} value={col.name}>
                  {col.name}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Alt grup başına hatalı birim sayısını içeren sayısal kolon (P/NP kartı)
            </p>
          </div>
        ) : null}

        {/* Alt Grup Boyutu / Kontrol Edilen (P/NP/U kartı) */}
        {requiresSampleSizesColumn ? (
          <div>
            <label htmlFor="sample-sizes-column" className="block text-sm font-medium text-slate-700 mb-2">
              Alt Grup Boyutu / Kontrol Edilen
            </label>
            <select
              id="sample-sizes-column"
              value={state.sampleSizesColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, sampleSizesColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.sampleSizesColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="alt grup boyutu kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {numericColumns.map((col) => (
                <option key={col.name} value={col.name}>
                  {col.name}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Her alt grupta kontrol edilen birim sayısı (örneklem boyutu, sayısal kolon)
            </p>
          </div>
        ) : null}

        {/* Hata / Kusur Sayısı (C/U kartı) */}
        {requiresDefectsColumn ? (
          <div>
            <label htmlFor="defects-column" className="block text-sm font-medium text-slate-700 mb-2">
              Hata / Kusur Sayısı
            </label>
            <select
              id="defects-column"
              value={state.defectsColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, defectsColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.defectsColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="hata/kusur sayısı kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {numericColumns.map((col) => (
                <option key={col.name} value={col.name}>
                  {col.name}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Alt grup başına kusur/hata sayısını içeren sayısal kolon (C/U kartı)
            </p>
          </div>
        ) : null}

        {/* Kategori (Pareto) — part_column mekânizmasıyla aynı kategorik seçim */}
        {requiresCategoryColumn ? (
          <div>
            <label htmlFor="category-column" className="block text-sm font-medium text-slate-700 mb-2">
              Kategori
            </label>
            <select
              id="category-column"
              value={state.categoryColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, categoryColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.categoryColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="kategori kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {categoricalColumns.length > 0 ? (
                categoricalColumns.map((col) => (
                  <option key={col.name} value={col.name}>
                    {col.name}
                  </option>
                ))
              ) : (
                <option value="">Kolon bulunamadı</option>
              )}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Kusur/hata türünü ayıran kategorik değişken (ör. hata tipi, makine)
            </p>
          </div>
        ) : null}

        {/* Değer Türü (Pareto) */}
        {isParetoAnalysis ? (
          <div>
            <label htmlFor="value-field" className="block text-sm font-medium text-slate-700 mb-2">
              Değer Türü
            </label>
            <select
              id="value-field"
              value={state.valueField}
              onChange={(e) =>
                setState((prev) => ({
                  ...prev,
                  valueField: e.target.value === 'cost' ? 'cost' : 'count',
                }))
              }
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                isRunning
                  ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="değer türünü seçin"
            >
              <option value="count">Frekans/Sayı</option>
              <option value="cost">Maliyet</option>
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Pareto değeri frekans mı yoksa maliyet mi üzerinden hesaplanacak (varsayılan frekans)
            </p>
          </div>
        ) : null}

        {/* Pareto eşikleri — opsiyonel, boş bırakılırsa motor varsayılanı (80 / 5) */}
        {isParetoAnalysis ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="pareto-threshold" className="block text-sm font-medium text-slate-700 mb-2">
                Vital Few Eşiği (%)
              </label>
              <input
                id="pareto-threshold"
                type="number"
                min="0"
                max="100"
                step="any"
                value={state.paretoThreshold}
                onChange={(e) => setState((prev) => ({ ...prev, paretoThreshold: e.target.value }))}
                disabled={isRunning}
                className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                  isRunning
                    ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                    : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
                }`}
                placeholder="80"
                aria-label="vital few eşiği yüzdesi"
              />
              <p className="mt-1 text-xs text-slate-500">
                Kümülatif yüzde eşiği — vital few kategorileri bu eşikte belirlenir.
              </p>
            </div>
            <div>
              <label htmlFor="combine-others-threshold" className="block text-sm font-medium text-slate-700 mb-2">
                Diğerlerinde Birleştirme Eşiği (%)
              </label>
              <input
                id="combine-others-threshold"
                type="number"
                min="0"
                max="100"
                step="any"
                value={state.combineOthersThreshold}
                onChange={(e) =>
                  setState((prev) => ({ ...prev, combineOthersThreshold: e.target.value }))
                }
                disabled={isRunning}
                className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                  isRunning
                    ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                    : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
                }`}
                placeholder="5"
                aria-label="diğerlerinde birleştirme eşiği yüzdesi"
              />
              <p className="mt-1 text-xs text-slate-500">
                Bu yüzdenin altındaki kategoriler &quot;Diğer&quot; altında birleştirilir.
              </p>
            </div>
          </div>
        ) : null}

        {/* Grup Kolunu */}
        {requiresGroupColumn ? (
          <div>
            <label htmlFor="group-column" className="block text-sm font-medium text-slate-700 mb-2">
              Grup Kolonu
            </label>
            <select
              id="group-column"
              value={state.groupColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, groupColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.groupColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
            }`}
              aria-label="grup kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
                {groupColumns.length > 0 ? (
                  groupColumns.map((col) => (
                    <option key={col.name} value={col.name}>
                      {col.name}
                    </option>
                  ))
                ) : (
                  <option value="">Kolon bulunamadı</option>
                )}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Grupları ayıran kategorik değişken (ör. vardiya, hat, makine)
            </p>
          </div>
) : null}

        {hasEqualVarOption && (
          <div className="form-check mb-3">
            <input
              className="form-check-input"
              type="checkbox"
              id="equal-var"
              checked={false}
              onChange={() => {}}
              disabled={isRunning}
            />
            <label className="form-check-label text-sm text-slate-700" htmlFor="equal-var">
              Varyanslar eşit (pooled t)
            </label>
          </div>
        )}

        {hasPosthocOption && (
          <select
            className={`w-full px-3 py-2 rounded-lg border border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500 ${
              isRunning ? 'bg-slate-100 cursor-not-allowed border-slate-200' : ''
            }`}
            disabled={isRunning}
          >
            <option value="tukey">Tukey</option>
            <option value="games_howell">Games-Howell</option>
          </select>
        )}

        {/* Parça Kolonu (Gage R&R) */}
        {showPartOperatorColumns && (
          <div>
            <label htmlFor="part-column" className="block text-sm font-medium text-slate-700 mb-2">
              Parça (rastgele etken)
            </label>
            <select
              id="part-column"
              value={state.partColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, partColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.partColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="parça kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {categoricalColumns.length > 0 ? (
                categoricalColumns.map((col) => (
                  <option key={col.name} value={col.name}>
                    {col.name}
                  </option>
                ))
              ) : (
                <option value="">Kolon bulunamadı</option>
              )}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Parçaları ayıran kategorik değişken (ör. parça no, numune)
            </p>
          </div>
        )}

        {/* Operatör Kolonu (Gage R&R) */}
        {showPartOperatorColumns && (
          <div>
            <label htmlFor="operator-column" className="block text-sm font-medium text-slate-700 mb-2">
              Operatör
            </label>
            <select
              id="operator-column"
              value={state.operatorColumn ?? ''}
              onChange={(e) => setState((prev) => ({ ...prev, operatorColumn: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                !state.operatorColumn || isRunning
                  ? 'bg-slate-100 text-slate-500 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="operatör kolonunu seçin"
            >
              <option value="">Bir kolon seçin</option>
              {categoricalColumns.length > 0 ? (
                categoricalColumns.map((col) => (
                  <option key={col.name} value={col.name}>
                    {col.name}
                  </option>
                ))
              ) : (
                <option value="">Kolon bulunamadı</option>
              )}
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Operatörleri ayıran kategorik değişken (ör. ölçen kişi, cihaz)
            </p>
          </div>
        )}

        {/* Hesap Yöntemi (Gage R&R) */}
        {showMethodSelect && (
          <div>
            <label htmlFor="method" className="block text-sm font-medium text-slate-700 mb-2">
              Hesap Yöntemi
            </label>
            <select
              id="method"
              value={state.method}
              onChange={(e) => setState((prev) => ({ ...prev, method: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border ${
                isRunning
                  ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                  : 'bg-white text-slate-900 border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              aria-label="hesap yöntemini seçin"
            >
              <option value="anova">ANOVA / Varyans Analizi</option>
              <option value="xbar_r">Xbar-R / Ortalama-Açıklık</option>
            </select>
            <p className="mt-1 text-xs text-slate-500">
              Varyans bileşenleri için ANOVA veya Xbar-R yöntemi
            </p>
          </div>
        )}

        {/* Tolerans (Gage R&R) */}
        {showTolerance && (
          <div>
            <label htmlFor="tolerance" className="block text-sm font-medium text-slate-700 mb-2">
              Tolerans (USL-LSL)
            </label>
            <input
              id="tolerance"
              type="number"
              step="any"
              value={state.tolerance}
              onChange={(e) => setState((prev) => ({ ...prev, tolerance: e.target.value }))}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                isRunning
                  ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                  : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
              placeholder="Örn: 0.5"
              aria-label="tolerans değerini girin"
            />
            <p className="mt-1 text-xs text-slate-500">
              İşlem toleransı (USL - LSL). %SV-Tolerans hesaplaması için opsiyonel.
            </p>
          </div>
        )}

        {/* Alt grup boyu */}
        {showSubgroupSize && (
          <div>
            <label htmlFor="subgroup-size" className="block text-sm font-medium text-slate-700 mb-2">
              Alt Grup Boyu
            </label>
            <input
              id="subgroup-size"
              type="number"
              min="1"
              value={state.subgroupSize}
              onChange={(e) => handleSubgroupSizeChange(e.target.value)}
              disabled={isRunning}
              className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                isRunning
                  ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                  : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
              }`}
            />
            <p className="mt-1 text-xs text-slate-500">
              Sadece{' '}
              {state.selectedAnalysisId === 'xbar_r_chart'
                ? 'X̄-R'
                : state.selectedAnalysisId === 'xbar_s_chart'
                ? 'X̄-S'
                : 'Kalite Panosu'}{' '}
              için.
            </p>
          </div>
        )}

        {/* USL / LSL / Hedef */}
        {showSpecLimits && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label htmlFor="usl" className="block text-sm font-medium text-slate-700 mb-2">
                USL (Üst Sınır)
              </label>
              <input
                id="usl"
                type="number"
                step="any"
                value={state.usl}
                onChange={(e) => handleSpecChange('usl', e.target.value)}
                disabled={isRunning}
                className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                  isRunning
                    ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                    : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
                }`}
                placeholder="USL"
              />
            </div>
            <div>
              <label htmlFor="lsl" className="block text-sm font-medium text-slate-700 mb-2">
                LSL (Alt Sınır)
              </label>
              <input
                id="lsl"
                type="number"
                step="any"
                value={state.lsl}
                onChange={(e) => handleSpecChange('lsl', e.target.value)}
                disabled={isRunning}
                className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                  isRunning
                    ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                    : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
                }`}
                placeholder="LSL"
              />
            </div>
            <div>
              <label htmlFor="target" className="block text-sm font-medium text-slate-700 mb-2">
                Hedef
              </label>
              <input
                id="target"
                type="number"
                step="any"
                value={state.target}
                onChange={(e) => handleSpecChange('target', e.target.value)}
                disabled={isRunning}
                className={`w-full px-3 py-2 rounded-lg border text-slate-900 ${
                  isRunning
                    ? 'bg-slate-100 cursor-not-allowed border-slate-200'
                    : 'bg-white border-slate-300 focus-visible:ring-2 focus-visible:ring-blue-500'
                }`}
                placeholder="Hedef"
              />
            </div>
          </div>
        )}

        {/* Çalıştır butonu */}
        <div className="pt-2">
          <button
            onClick={handleRun}
            disabled={!canRun || isRunning}
            className={`w-full py-3 px-4 rounded-lg font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${
              canRun && !isRunning
                ? 'bg-blue-600 text-white hover:bg-blue-700 focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2'
                : 'bg-slate-200 text-slate-500'
            }`}
          >
            {isRunning ? 'Hesaplanıyor…' : 'Analizi Çalıştır'}
          </button>
        </div>
      </div>
    </section>
  );
}
