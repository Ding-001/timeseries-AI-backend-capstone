import React, { useRef, useState } from "react";
import Papa from "papaparse";
import Sidebar from "./Sidebar";

// 欄位名稱
const REQUIRED_FIELDS = ["month"];

export default function UploadData() {
  const fileInput = useRef(null);
  const [preview, setPreview] = useState([]);
  const [headers, setHeaders] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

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
    <div className="flex min-h-screen w-screen bg-[#f0f0ff]">
      <Sidebar />
      <div className="flex-1 flex flex-col">
        {/* 標題列 */}
        <div className="w-full bg-[#aab4f8] text-center py-[10px] border-b border-[#888] shadow-sm">
          <span className="text-black font-bold tracking-widest italic text-3xl" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
            CODE DANCE
          </span>
        </div>

        <div className="max-w-3xl mx-auto p-[32px] w-full">
          <h2 className="mb-[8px] text-lg font-semibold">Upload data</h2>
          <div className="flex gap-[20px] mb-[16px]">
            <button className="bg-[#aab4f8] rounded px-[32px] py-[4px] font-bold" onClick={() => fileInput.current.click()}>CSV</button>
            {/* Excel、API只是佔位，如果需要可自己加事件 */}
            <button className="bg-[#aab4f8] rounded px-[32px] py-[4px] font-bold opacity-50 cursor-not-allowed">Excel</button>
            <button className="bg-[#aab4f8] rounded px-[32px] py-[4px] font-bold opacity-50 cursor-not-allowed">Api</button>
          </div>
          {/* 隱藏的 file input */}
          <input
            type="file"
            ref={fileInput}
            style={{ display: "none" }}
            accept=".csv"
            onChange={handleFileChange}
          />
          <div className="mb-[12px] font-medium">Preview</div>
          <div className="border rounded bg-white mb-[12px] overflow-x-auto" style={{ minHeight: 400, maxHeight: 600 }}>
            {preview.length > 0 ? (
              <table className="min-w-full text-sm">
                <thead className="bg-gray-50">
                  <tr>
                    {headers.map((h) => <th key={h} className="border px-[12px] py-[8px] text-left font-semibold">{h}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {preview.map((row, i) => (
                    <tr key={i} className="hover:bg-gray-50">
                      {headers.map((h) => (
                        <td key={h} className="border px-[12px] py-[8px]">{row[h]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="text-gray-400 p-[32px] text-center text-lg">請先上傳CSV檔案</div>
            )}
          </div>
          {/* 錯誤警告 */}
          {error && <div className="text-red-500 mb-[12px]">{error}</div>}
          {success && <div className="text-green-600 mb-[12px]">{success}</div>}
          <button
            className="bg-[#aab4f8] px-[80px] py-[8px] rounded font-bold mx-auto block"
            onClick={handleUpload}
            disabled={preview.length === 0}
          >
            Upload
          </button>
        </div>
      </div>
    </div>
  );
}

