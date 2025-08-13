import React, { useMemo } from "react";
import { DataGrid } from "react-data-grid";
import "react-data-grid/lib/styles.css";
import { useUser } from "../UserContext";

export default function DataPreviewTable({
  headers,
  data,
  hasFileSelected,
  success,
}) {
  const { isDarkMode } = useUser();

  if (success) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-green-400 whitespace-pre-line text-sm animate-fade-in tech-glow-text">
          {success}
        </div>
      </div>
    );
  }

  if (!headers || headers.length === 0 || !data || data.length === 0) {
    if (hasFileSelected) {
      return (
        <div className="flex items-center justify-center h-full relative overflow-hidden tech-glass-card">
          <div className="absolute inset-0 file-processing-scanner">
            <div className="tech-scan-beam"></div>
            <div
              className="tech-scan-beam"
              style={{ animationDelay: "0.7s" }}
            ></div>
            <div
              className="tech-scan-beam"
              style={{ animationDelay: "1.4s" }}
            ></div>
          </div>

          <div className="relative z-10 text-tech-cyan-400 animate-pulse">
            Processing file...
          </div>
        </div>
      );
    }

    return (
      <div className="flex items-center justify-center h-full">
        <div
          className={`text-lg ${
            isDarkMode ? "text-white/60" : "text-gray-600"
          } animate-fade-in`}
        >
          Please upload CSV or Excel file to preview
        </div>
      </div>
    );
  }

  const columns = useMemo(
    () => [
      {
        key: "rowNumber",
        name: "#",
        width: 60,
        frozen: true,
        formatter: ({ row, rowIdx }) => (
          <div
            className={`text-center font-medium ${
              isDarkMode ? "text-tech-cyan-400/80" : "text-tech-cyan-600"
            }`}
          >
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
          <div
            className={`px-2 ${isDarkMode ? "text-white/90" : "text-gray-800"}`}
            title={row[header] || ""}
          >
            {row[header] || ""}
          </div>
        ),
        headerCellClass: "rdg-header-cell-custom",
        cellClass: "rdg-cell-custom",
      })),
    ],
    [headers, isDarkMode]
  );

  // Prepare row data
  const rows = useMemo(
    () =>
      data.map((row, index) => ({
        ...row,
        id: index,
        rowNumber: index + 1,
      })),
    [data]
  );

  return (
    <div className="relative h-full data-grid-container">
      <DataGrid
        key={`${headers.length}-${headers.join(",")}`} // Add key to force re-render
        rows={rows}
        columns={columns}
        className="rdg-tech-theme fill"
        rowKeyGetter={(row) => row.id}
        style={{
          "--rdg-selection-color": "#06b6d4",
          "--rdg-font-size": "14px",
        }}
      />

      {/* right bottom corner cell count */}
      <div
        className={`absolute bottom-2 right-2 z-30 backdrop-blur-sm px-3 py-1 rounded-lg border text-xs pointer-events-none ${
          isDarkMode
            ? "bg-slate-900/90 border-tech-cyan-400/30 text-tech-cyan-400/80"
            : "bg-white/90 border-tech-cyan-600/30 text-tech-cyan-600"
        }`}
      >
        {data.length} rows × {headers.length} columns
      </div>
    </div>
  );
}
