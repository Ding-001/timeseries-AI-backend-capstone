import React, { useState } from "react";
import Sidebar from "./Sidebar";

export default function History() {
  const [uploadSearch, setUploadSearch] = useState("");
  const [uploadHistory, setUploadHistory] = useState([
    { id: 1, name: "Sales_Data_2024.csv", date: "2024-01-15", selected: false },
    { id: 2, name: "Customer_Info.xlsx", date: "2024-01-20", selected: false },
    { id: 3, name: "Inventory_Report.csv", date: "2024-01-25", selected: false },
    { id: 4, name: "Financial_Data.xlsx", date: "2024-02-01", selected: false },
  ]);

  const [resultSearch, setResultSearch] = useState("");
  const [resultHistory, setResultHistory] = useState([
    { id: 1, question: "What are the sales trends?", data: "Sales_Data_2024.csv", date: "2024-01-16", selected: false },
    { id: 2, question: "How many customers in total?", data: "Customer_Info.xlsx", date: "2024-01-21", selected: false },
    { id: 3, question: "What items are low in stock?", data: "Inventory_Report.csv", date: "2024-01-26", selected: false },
    { id: 4, question: "Monthly revenue analysis?", data: "Financial_Data.xlsx", date: "2024-02-02", selected: false },
  ]);

  const toggleUpload = (id) => {
    setUploadHistory((prev) =>
      prev.map((item) => (item.id === id ? { ...item, selected: !item.selected } : item))
    );
  };
  const toggleResult = (id) => {
    setResultHistory((prev) =>
      prev.map((item) => (item.id === id ? { ...item, selected: !item.selected } : item))
    );
  };
  const deleteUploads = () => setUploadHistory((prev) => prev.filter((item) => !item.selected));
  const deleteResults = () => setResultHistory((prev) => prev.filter((item) => !item.selected));

  const filteredUpload = uploadHistory.filter((item) =>
    item.name.toLowerCase().includes(uploadSearch.toLowerCase())
  );
  const filteredResult = resultHistory.filter(
    (item) =>
      item.question.toLowerCase().includes(resultSearch.toLowerCase()) ||
      item.data.toLowerCase().includes(resultSearch.toLowerCase())
  );

  return (
    <div className="flex h-screen w-screen relative app-background overflow-hidden">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 - 固定在顶部 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg tech-glass-card flex-shrink-0">
          <span className="tech-title font-bold tracking-widest text-[22px] tech-float tracking-[0.12em]">
            CODE DANCE
          </span>
        </div>

        {/* 内容区域 - 可滚动 */}
        <div className="flex-1 overflow-y-auto">
          <div className="flex items-center justify-center p-[32px] min-h-full">
            <div className="max-w-[1300px] w-full tech-glass-card tech-border bg-white dark:bg-gray-800 rounded-3xl p-12 shadow-tech-card">

            {/* Upload history section */}
            <div className="mb-[32px] px-[20px] mt-[16px]">
              <h2 className="text-[18px] font-semibold mb-[16px] text-tech-cyan-400" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>Upload history</h2>
              <input
                type="text"
                placeholder="Search uploaded files..."
                value={uploadSearch}
                onChange={(e) => setUploadSearch(e.target.value)}
                className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] mb-[8px] bg-white dark:bg-gray-800 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
                style={{ borderRadius: '12px' }}
              />
              <div className="border border-gray-300 dark:border-gray-600 p-[16px] bg-white dark:bg-gray-800 min-h-[140px]" style={{ borderRadius: '12px' }}>
                <div className="space-y-[8px]">
                  {filteredUpload.map((item) => (
                    <label key={item.id} className="flex items-center gap-[8px] hover:bg-gray-50 dark:hover:bg-gray-700 p-[4px] rounded-lg">
                      <input
                        type="checkbox"
                        checked={item.selected}
                        onChange={() => toggleUpload(item.id)}
                        className="w-[16px] h-[16px] accent-indigo-500 dark:accent-blue-400"
                      />
                      <div className="flex-1">
                        <span className="text-[14px] font-medium text-black dark:text-gray-100">{item.name}</span>
                        <span className="text-[12px] text-gray-500 dark:text-gray-400 ml-[8px]">({item.date})</span>
                      </div>
                    </label>
                  ))}
                  {filteredUpload.length === 0 && (
                    <div className="text-[14px] text-gray-500 dark:text-gray-400 text-center py-[16px]">
                      {uploadSearch ? "No files found" : "No uploaded files"}
                    </div>
                  )}
                </div>
              </div>
              <button
                onClick={deleteUploads}
                disabled={!uploadHistory.some((i) => i.selected)}
                className="mt-[12px] bg-[#aab4f8] dark:bg-gray-700 px-[24px] py-[8px] rounded-lg text-[14px] font-medium hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50 disabled:cursor-not-allowed text-black dark:text-gray-100"
              >
                Delete Selected
              </button>
            </div>

            {/* Result history section */}
            <div className="mb-[32px] px-[20px] mt-[16px]">
              <h2 className="text-[18px] font-semibold mb-[16px] text-tech-cyan-400" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>Result history</h2>
              <input
                type="text"
                placeholder="Search questions or data..."
                value={resultSearch}
                onChange={(e) => setResultSearch(e.target.value)}
                className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] mb-[8px] bg-white dark:bg-gray-800 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400"
                style={{ borderRadius: '12px' }}
              />
              <div className="border border-gray-300 dark:border-gray-600 p-[16px] bg-white dark:bg-gray-800 min-h-[140px]" style={{ borderRadius: '12px' }}>
                <div className="space-y-[8px]">
                  {filteredResult.map((item) => (
                    <label key={item.id} className="flex items-start gap-[8px] hover:bg-gray-50 dark:hover:bg-gray-700 p-[4px] rounded-lg">
                      <input
                        type="checkbox"
                        checked={item.selected}
                        onChange={() => toggleResult(item.id)}
                        className="w-[16px] h-[16px] accent-indigo-500 dark:accent-blue-400 mt-1"
                      />
                      <div className="flex-1">
                        <div className="text-[14px] font-medium text-black dark:text-gray-100">{item.question}</div>
                        <div className="text-[12px] text-gray-600 dark:text-gray-300">Used data: {item.data}</div>
                        <div className="text-[12px] text-gray-500 dark:text-gray-400">{item.date}</div>
                      </div>
                    </label>
                  ))}
                  {filteredResult.length === 0 && (
                    <div className="text-[14px] text-gray-500 dark:text-gray-400 text-center py-[16px]">
                      {resultSearch ? "No results found" : "No question history"}
                    </div>
                  )}
                </div>
              </div>
              <button
                onClick={deleteResults}
                disabled={!resultHistory.some((i) => i.selected)}
                className="mt-[12px] bg-[#aab4f8] dark:bg-gray-700 px-[24px] py-[8px] rounded-lg text-[14px] font-medium hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50 disabled:cursor-not-allowed text-black dark:text-gray-100"
              >
                Delete Selected
              </button>
            </div>

            </div>
          </div>
        </div>
      </div>
    </div>
  );
}