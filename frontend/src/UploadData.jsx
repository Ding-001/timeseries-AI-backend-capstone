import React, { useRef, useState } from "react";
import Papa from "papaparse";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";

// 欄位名稱
const REQUIRED_FIELDS = ["month"];

export default function UploadData() {
  const fileInput = useRef(null);
  const [preview, setPreview] = useState([]);
  const [headers, setHeaders] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const { isDarkMode } = useUser();

  // 選擇檔案就即刻解析前五行
  const handleFileChange = (e) => {
    setError("");
    setSuccess("");
    const file = e.target.files[0];
    if (!file) return;
    Papa.parse(file, {
      header: true,
      skipEmptyLines: true,
      complete: (result) => {
        setHeaders(result.meta.fields || []);
        setPreview(result.data.slice(0, 5));
      },
    });
  };

  // 點Upload檢查欄位
  const handleUpload = () => {
    setError("");
    setSuccess("");
    // 必要欄位都要有
    const missing = REQUIRED_FIELDS.filter(f => !headers.includes(f));
    if (missing.length > 0) {
      setError(`Warning: Incomplete fields: ${missing.join(", ")}`);
      return;
    }
    setSuccess("UPLOAD SUSSCESSFUL！");
  };

  return (
    <div 
      className="flex min-h-screen w-screen"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
      <Sidebar />
      <div className="flex-1 flex flex-col">
        {/* 標題列 */}
        <div 
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm"
          style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
        >
          <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
            CODE DANCE
          </span>
        </div>

        <div className="max-w-3xl mx-auto p-[32px] w-full">
          <h2 className="mb-[8px] text-lg font-semibold text-black dark:text-gray-100">Upload data</h2>
          <div className="flex gap-[20px] mb-[16px]">
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold text-black dark:text-gray-100 hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition" 
              onClick={() => fileInput.current.click()}
              style={{ borderRadius: '12px' }}
            >
              CSV
            </button>
            {/* Excel、API只是佔位，如果需要可自己加事件 */}
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold opacity-50 cursor-not-allowed text-black dark:text-gray-100"
              style={{ borderRadius: '12px' }}
            >
              Excel
            </button>
            <button 
              className="bg-[#aab4f8] dark:bg-gray-700 px-[32px] py-[4px] font-bold opacity-50 cursor-not-allowed text-black dark:text-gray-100"
              style={{ borderRadius: '12px' }}
            >
              Api
            </button>
          </div>
          {/* 隱藏的 file input */}
          <input
            type="file"
            ref={fileInput}
            style={{ display: "none" }}
            accept=".csv"
            onChange={handleFileChange}
          />
          <div className="mb-[12px] font-medium text-black dark:text-gray-100">Preview</div>
          <div 
            className="border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 mb-[12px] overflow-x-auto" 
            style={{ minHeight: 400, maxHeight: 600, borderRadius: '12px' }}
          >
            {preview.length > 0 ? (
              <table className="min-w-full text-sm">
                <thead className="bg-gray-50 dark:bg-gray-700">
                  <tr>
                    {headers.map((h) => <th key={h} className="border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-left font-semibold text-black dark:text-gray-100">{h}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {preview.map((row, i) => (
                    <tr key={i} className="hover:bg-gray-50 dark:hover:bg-gray-700">
                      {headers.map((h) => (
                        <td key={h} className="border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-black dark:text-gray-100">{row[h]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="text-gray-400 dark:text-gray-500 p-[32px] text-center text-lg">Please upload CSV file</div>
            )}
          </div>
          {/* 錯誤警告 */}
          {error && <div className="text-red-500 dark:text-red-400 mb-[12px]">{error}</div>}
          {success && <div className="text-green-600 dark:text-green-400 mb-[12px]">{success}</div>}
          <button
            className="bg-[#aab4f8] dark:bg-gray-700 px-[80px] py-[8px] font-bold mx-auto block text-black dark:text-gray-100 hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50"
            onClick={handleUpload}
            disabled={preview.length === 0}
            style={{ borderRadius: '12px' }}
          >
            Upload
          </button>
        </div>
      </div>
    </div>
  );
}

