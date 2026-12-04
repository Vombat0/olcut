'use client';

import { useCallback, useRef, useState } from 'react';
import { UploadGuide } from './UploadGuide';

interface DataSourcePanelProps {
  onFileSelected: (file: File) => void;
  onDragStart?: () => void;
  onDragEnd?: () => void;
}

interface DataSourcePanelState {
  isDragging: boolean;
  isUploading: boolean;
  error: string | null;
}

export function DataSourcePanel({
  onFileSelected,
  onDragStart,
  onDragEnd,
}: DataSourcePanelProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [state, setState] = useState<DataSourcePanelState>({
    isDragging: false,
    isUploading: false,
    error: null,
  });

  const handleDragOver = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setState((prev) => ({ ...prev, isDragging: true }));
      onDragStart?.();
    },
    [onDragStart]
  );

  const handleDragLeave = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setState((prev) => ({ ...prev, isDragging: false }));
      onDragEnd?.();
    },
    [onDragEnd]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setState((prev) => ({ ...prev, isDragging: false }));
      onDragEnd?.();

      const file = e.dataTransfer.files[0];
      if (file) {
        handleFile(file);
      }
    },
    [onDragEnd]
  );

  const handleFileInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        handleFile(file);
      }
    },
    []
  );

  const handleFile = useCallback(
    (file: File) => {
      const allowed = ['.csv', '.tsv', '.xlsx', '.xls'];
      const name = file.name.toLowerCase();
      const valid = allowed.some((ext) => name.endsWith(ext));

      if (!valid) {
        setState({
          isDragging: false,
          isUploading: false,
          error: 'Lütfen CSV, TSV, XLSX veya XLS dosyası seçin.',
        });
        return;
      }

      setState((prev) => ({ ...prev, isUploading: true, error: null }));
      onFileSelected(file);
    },
    [onFileSelected]
  );

  const handleClick = useCallback(() => {
    fileInputRef.current?.click();
  }, []);

  return (
    <>
    <section
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      className={`rounded-xl border p-8 text-center transition-all duration-200 ${
        state.isDragging ? 'drag-over' : 'drag-border'
      }`}
      role="region"
      aria-label="veri yükleme alanı"
    >
      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,.tsv,.xlsx,.xls"
        onChange={handleFileInputChange}
        className="sr-only"
        aria-hidden="true"
      />

      {state.isUploading ? (
        <div className="flex flex-col items-center gap-3 animate-pulse" role="status" aria-live="polite">
          <div className="w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full" />
          <span className="text-sm text-slate-600">Dosya okunuyor…</span>
        </div>
      ) : state.error ? (
        <div className="error-box" role="alert" aria-live="assertive">
          {state.error}
        </div>
      ) : (
        <>
          <p className="text-sm font-medium text-slate-500 mb-2">
            CSV / Excel dosyasını buraya bırakın veya seçin
          </p>
          <button
            onClick={handleClick}
            className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-blue-600 bg-blue-50 rounded hover:bg-blue-100 transition-colors focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2"
          >
            Dosya seç
          </button>
          <p className="mt-2 text-xs text-slate-400">
            Maksimum 100 MB
          </p>
        </>
      )}
    </section>

    {/* Tek tık örnekler aynı handleFile doğrulamasından + onFileSelected akışından geçer. */}
    <UploadGuide onSampleSelected={handleFile} disabled={state.isUploading} />
    </>
  );
}
