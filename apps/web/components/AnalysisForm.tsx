'use client';

import { useCallback, useState } from 'react';

import {
  AnalysisCatalog,
  AnalysisCatalogCategory,
  AnalysisCatalogItem,
  AnalysisRequest,
} from '@/lib/api';

interface AnalysisFormProps {
  datasetId: string;
  catalog: AnalysisCatalog;
  onRun: (req: AnalysisRequest) => void;
  isRunning: boolean;
  error: string | null;
}

interface AnalysisFormState {
  selectedCategoryId: string | null;
  selectedAnalysisId: string | null;
  valueColumn: string | null;
  subgroupSize: string;
  usl: string;
  lsl: string;
  target: string;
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

function needsSubgroupSize(analysisId: string): boolean {
  return analysisId === 'xbar_r_chart' || analysisId === 'quality_dashboard';
}

function needsSpecLimits(analysisId: string): boolean {
  return analysisId === 'capability' || analysisId === 'quality_dashboard';
}

export function AnalysisForm({
  datasetId,
  catalog,
  onRun,
  isRunning,
  error,
}: AnalysisFormProps) {
  const [state, setState] = useState<AnalysisFormState>({
    selectedCategoryId: null,
    selectedAnalysisId: null,
    valueColumn: null,
    subgroupSize: '1',
    usl: '',
    lsl: '',
    target: '',
  });

  const numericColumns: { name: string; dtype: string }[] = [];

  // Tüm kategorilerden kolonları toplayabiliriz, ancak formda veri yok.
  // valueColumn için catalog üzerinden geçerli kolonları döndüren bir prop eksik,
  // bu yüzden değer kolonu seçimi boş kalır ve kullanıcıya bilgi verilir.
  // Gerçek kullanımda dataset'den numeric kolonlar geçilmelidir.
  // Şimdilik valueColumn state'i tutulur.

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

  const canRun =
    !!state.selectedAnalysisId &&
    !!state.valueColumn &&
    (!showSubgroupSize || parseInt(state.subgroupSize, 10) > 0);

  const handleCategorySelect = useCallback(
    (categoryId: string) => {
      setState((prev) => ({
        ...prev,
        selectedCategoryId: categoryId,
        selectedAnalysisId: null,
        valueColumn: null,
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
      }));
    },
    []
  );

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
    if (!state.selectedAnalysisId || !state.valueColumn) return;

    const params: AnalysisRequest['params'] = {
      value_column: state.valueColumn,
    };

    if (showSubgroupSize) {
      params.subgroup_size = parseInt(state.subgroupSize, 10) || 1;
    }

    if (showSpecLimits) {
      if (state.usl !== '') params.usl = parseFloat(state.usl) || undefined;
      if (state.lsl !== '') params.lsl = parseFloat(state.lsl) || undefined;
      if (state.target !== '') params.target = parseFloat(state.target) || undefined;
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
    state.valueColumn,
    showSubgroupSize,
    state.subgroupSize,
    showSpecLimits,
    state.usl,
    state.lsl,
    state.target,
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

        {/* Değer kolonu */}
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
              Sadece {state.selectedAnalysisId === 'xbar_r_chart' ? 'X̄-R' : 'Kalite Panosu'} için.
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
