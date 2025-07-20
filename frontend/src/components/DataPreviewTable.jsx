import React, { useMemo } from 'react';
import { DataGrid } from 'react-data-grid';
import 'react-data-grid/lib/styles.css';

export default function DataPreviewTable({ headers, data }) {
  // 如果没有数据，显示空状态
  if (!headers || headers.length === 0 || !data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-full min-h-[400px]">
        <div className="text-white/60 text-lg">
          Please upload CSV or Excel file to preview
        </div>
      </div>
    );
  }

  // 创建列配置
  const columns = useMemo(
    () => [
      {
        key: 'rowNumber',
        name: '#',
        width: 60,
        frozen: true,
        formatter: ({ row, rowIdx }) => (
          <div className="text-center font-medium text-tech-cyan-400/80">
            {rowIdx + 1}
          </div>
        ),
      },
      ...headers.map((header, index) => ({
        key: header,
        name: header,
        minWidth: 150,
        resizable: true,
        formatter: ({ row }) => (
          <div className="px-2" title={row[header] || ''}>
            {row[header] || ''}
          </div>
        ),
        headerCellClass: 'rdg-header-cell-custom',
        cellClass: 'rdg-cell-custom',
      })),
    ],
    [headers]
  );

  // 准备行数据
  const rows = useMemo(
    () => data.map((row, index) => ({
      ...row,
      id: index,
      rowNumber: index + 1,
    })),
    [data]
  );

  return (
    <div className="relative h-full data-grid-container">
      <DataGrid
        rows={rows}
        columns={columns}
        className="rdg-tech-theme fill"
        rowKeyGetter={(row) => row.id}
        style={{
          '--rdg-color-text': 'rgba(255, 255, 255, 0.9)',
          '--rdg-color-text-selected': '#06b6d4',
          '--rdg-background-color': 'transparent',
          '--rdg-header-background-color': 'rgba(30, 41, 59, 0.9)',
          '--rdg-row-hover-background-color': 'rgba(6, 182, 212, 0.05)',
          '--rdg-row-selected-background-color': 'rgba(6, 182, 212, 0.1)',
          '--rdg-checkbox-color': '#06b6d4',
          '--rdg-checkbox-color-checked': '#06b6d4',
          '--rdg-checkbox-color-indeterminate': '#06b6d4',
          '--rdg-border-color': 'rgba(6, 182, 212, 0.2)',
          '--rdg-header-border-color': 'rgba(6, 182, 212, 0.5)',
          '--rdg-selection-color': '#06b6d4',
          '--rdg-font-size': '14px',
        }}
      />

      {/* 右下角单元格计数 */}
      <div className="absolute bottom-2 right-2 z-30 bg-slate-900/90 backdrop-blur-sm px-3 py-1 rounded-lg border border-tech-cyan-400/30 text-xs text-tech-cyan-400/80 pointer-events-none">
        {data.length} rows × {headers.length} columns
      </div>
    </div>
  );
}