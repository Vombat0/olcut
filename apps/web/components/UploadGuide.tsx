'use client';

import { useState } from 'react';

/**
 * Açılış sayfası yükleme rehberi + tek tık örnek veri.
 *
 * Örnek dosyalar apps/web/public/samples/ altındadır. Yükleme, mevcut
 * DataSourcePanel akışına (handleFile) devredilir; burada ayrı bir upload
 * durum makinesi yoktur.
 */

export interface SamplePreset {
  label: string;
  file: string;
}

export const SAMPLE_PRESETS: readonly SamplePreset[] = [
  { label: 'Ölçüm (I-MR/Kart)', file: 'olcumler_turkce.csv' },
  { label: 'Gage R&R', file: 'msa_kalibrasyon.csv' },
  { label: 'Hatalı Birim (P)', file: 'uygun_degil_p.csv' },
  { label: 'Hata Türleri (Pareto)', file: 'hata_turleri.csv' },
  { label: 'Regresyon', file: 'gerilim_dayanim.csv' },
];

interface UploadGuideProps {
  onSampleSelected: (file: File) => void;
  disabled?: boolean;
}

const GUIDE_ITEMS: Array<{ title: string; detail: string }> = [
  {
    title: 'Desteklenen formatlar',
    detail: 'CSV, TSV, XLSX/XLS — 100 MB’a kadar',
  },
  {
    title: 'Ayraç',
    detail: 'Virgül veya noktalı virgül otomatik algılanır',
  },
  {
    title: 'Sayılar',
    detail: 'Türkçe onay (10,5) veya İngilizce nokta (10.5) otomatik',
  },
  {
    title: 'Kodlama',
    detail: 'UTF-8 ve Windows-1254 otomatik algılanır',
  },
  {
    title: 'Kolonlar',
    detail: 'İlk satır kolon adları; en az bir ölçüm değeri sütunu',
  },
  {
    title: 'İsteğe bağlı',
    detail: 'Grup / parça / operatör kolonları ekleyebilirsiniz',
  },
];

export function UploadGuide({ onSampleSelected, disabled }: UploadGuideProps) {
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSample(preset: SamplePreset) {
    setError(null);
    setLoadingSample(preset.file);
    try {
      // HF static export basePath/assetPrefix kullanırsa da doğru çözülsün.
      const url = new URL(`samples/${preset.file}`, document.baseURI).toString();
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const blob = await response.blob();
      const file = new File([blob], preset.file, { type: 'text/csv' });
      onSampleSelected(file);
    } catch {
      setError('Örnek dosya yüklenemedi. Sayfayı yenileyip tekrar deneyin.');
    } finally {
      setLoadingSample(null);
    }
  }

  return (
    <section
      className="mt-6 rounded-xl border border-slate-200 bg-white p-5 print:hidden"
      aria-label="veri yükleme rehberi"
    >
      <h3 className="text-sm font-semibold text-slate-800">Veri yükleme rehberi</h3>

      <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
        {GUIDE_ITEMS.map((item) => (
          <div key={item.title} className="flex gap-1.5">
            <dt className="shrink-0 font-medium text-slate-700">{item.title}:</dt>
            <dd className="text-slate-500">{item.detail}</dd>
          </div>
        ))}
      </dl>

      <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="mb-1.5 text-xs font-medium text-slate-500">Örnek satırlar</p>
          <table className="border-collapse text-xs text-slate-600">
            <thead>
              <tr className="bg-slate-50 text-left">
                <th className="border border-slate-200 px-2 py-1 font-medium">deger</th>
                <th className="border border-slate-200 px-2 py-1 font-medium">parca</th>
                <th className="border border-slate-200 px-2 py-1 font-medium">operator</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              <tr>
                <td className="border border-slate-200 px-2 py-1">10,123</td>
                <td className="border border-slate-200 px-2 py-1">P1</td>
                <td className="border border-slate-200 px-2 py-1">O1</td>
              </tr>
              <tr>
                <td className="border border-slate-200 px-2 py-1">10,145</td>
                <td className="border border-slate-200 px-2 py-1">P1</td>
                <td className="border border-slate-200 px-2 py-1">O2</td>
              </tr>
              <tr>
                <td className="border border-slate-200 px-2 py-1">10,112</td>
                <td className="border border-slate-200 px-2 py-1">P1</td>
                <td className="border border-slate-200 px-2 py-1">O1</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="sm:max-w-xs">
          <p className="mb-1.5 text-xs font-medium text-slate-500">Hemen dene</p>
          <div className="flex flex-wrap gap-1.5">
            {SAMPLE_PRESETS.map((preset) => (
              <button
                key={preset.file}
                type="button"
                onClick={() => handleSample(preset)}
                disabled={disabled || loadingSample !== null}
                className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 transition-colors hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 focus-visible:ring-2 focus-visible:ring-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loadingSample === preset.file ? 'Yükleniyor…' : preset.label}
              </button>
            ))}
          </div>
          {error && (
            <p className="mt-2 text-xs text-red-600" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>

      <p className="mt-4 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-500">
        Veriniz tarayıcınızdan çıkmaz — tüm hesaplamalar bilgisayarınızda yapılır.
      </p>
    </section>
  );
}
