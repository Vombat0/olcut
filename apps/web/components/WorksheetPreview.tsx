import React from 'react';

interface WorksheetPreviewProps {
  rows: string[][];
  columnNames?: string[];
  maxRows?: number;
  note?: string;
}

const WorksheetPreview: React.FC<WorksheetPreviewProps> = ({
  rows,
  columnNames,
  maxRows = 20,
  note,
}) => {
  const displayedRows = rows.length > maxRows ? maxRows : rows.length;
  const showNote = rows.length > maxRows || note;
  const rowCount = rows.length;

  // Helper to check if a string is numeric based on the provided regex
  const isNumeric = (str: string): boolean => /^-?\d+([.,]\d+)?$/.test(str);

  // Helper to render cell content
  const renderCell = (value: string, isNumericCell: boolean): React.ReactNode => {
    if (value === "") {
      return <span className="text-slate-300">—</span>;
    }

    const isLongText = value.length > 40;
    const displayValue = isLongText ? value.substring(0, 40) + '...' : value;

    const cellClasses = isNumericCell
      ? 'text-right tabular-nums'
      : 'text-left';

    return (
      <span
        className={`${cellClasses} px-3 py-1.5 whitespace-nowrap`}
        title={value}
      >
        {isLongText ? displayValue : value}
      </span>
    );
  };

  // Handle empty state
  if (rowCount === 0) {
    return (
      <div role="region" aria-label="Veri önizlemesi" className="flex flex-col items-center justify-center h-96 border-2 border-dashed border-slate-300 p-8 rounded-lg">
        <svg className="w-10 h-10 text-slate-400 mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 13h6m-3-3v6m-9 1V7a2 2 0 012-2h6l2 2h4a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2v-3z" /></svg>
        <p className="text-slate-500 text-center">Önizlenecek veri yok.</p>
      </div>
    );
  }

  // Determine column headers
  const colCount = rows[0]?.length || 0;
  const columnHeaders = columnNames || Array(colCount).fill('Kolon');
  
  return (
    <div role="region" aria-label="Veri önizlemesi" tabIndex={0} className="overflow-x-auto max-h-96 relative">
      <table className="w-full text-sm border-collapse">
        <caption className="sr-only">Veri önizlemesi</caption>
        
        {/* Table Head */}
        {columnNames && (
          <thead className="sticky top-0 z-10">
            <tr>
              {/* Row Number Header */}
              <th scope="col" className="px-3 py-1.5 text-center bg-slate-100 font-medium text-slate-700 tabular-nums sticky left-0 bg-white">#</th>
              {/* Column Name Headers */}
              {columnHeaders.map((header, index) => (
                <th key={index} scope="col" className="px-3 py-1.5 bg-slate-100 font-medium text-slate-700 sticky top-0 z-10">
                  {header}
                </th>
              ))}
            </tr>
          </thead>
        )}

        {/* Table Body */}
        <tbody>
          {rows.slice(0, displayedRows).map((row, rowIndex) => {
            const displayRowIndex = rowIndex + 1;
            return (
              <tr key={rowIndex} className="border-b border-slate-100 hover:bg-slate-50">
                {/* Row Number Cell */}
                <td className="text-slate-400 tabular-nums select-none px-3 py-1.5 text-center sticky left-0 bg-white">
                  {displayRowIndex}
                </td>
                
                {/* Data Cells */}
                {row.map((cellValue, colIndex) => (
                  <td key={colIndex} className="px-3 py-1.5 whitespace-nowrap">
                    {renderCell(cellValue, isNumeric(cellValue))}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
      
      {/* Note */}
      {showNote && (
        <p className={`text-xs mt-1 ${note ? 'text-slate-600' : 'text-slate-400'}`}>
          {note || (rowCount > maxRows ? `İlk ${maxRows} satır gösteriliyor` : `${rowCount} satır`)}
        </p>
      )}
    </div>
  );
};

export { WorksheetPreview };