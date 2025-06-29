import React, { useState } from "react";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";

export default function UserSetting() {
  const { currentUser, isDarkMode } = useUser();
  
  // 如果沒有登入用戶，顯示預設資料
  const userInfo = currentUser || {
    name: "Not logged in",
    email: "No email",
    role: "No role"
  };

  // 搜尋狀態
  const [uploadSearch, setUploadSearch] = useState("");
  const [resultSearch, setResultSearch] = useState("");

  // 模擬上傳歷史資料
  const [uploadHistory, setUploadHistory] = useState([
    { id: 1, name: "Sales_Data_2024.csv", date: "2024-01-15", selected: false },
    { id: 2, name: "Customer_Info.xlsx", date: "2024-01-20", selected: false },
    { id: 3, name: "Inventory_Report.csv", date: "2024-01-25", selected: false },
    { id: 4, name: "Financial_Data.xlsx", date: "2024-02-01", selected: false },
  ]);

  // 模擬結果歷史資料
  const [resultHistory, setResultHistory] = useState([
    { id: 1, question: "What are the sales trends?", data: "Sales_Data_2024.csv", date: "2024-01-16", selected: false },
    { id: 2, question: "How many customers in total?", data: "Customer_Info.xlsx", date: "2024-01-21", selected: false },
    { id: 3, question: "What items are low in stock?", data: "Inventory_Report.csv", date: "2024-01-26", selected: false },
    { id: 4, question: "Monthly revenue analysis?", data: "Financial_Data.xlsx", date: "2024-02-02", selected: false },
  ]);

  // 過濾上傳歷史
  const filteredUploadHistory = uploadHistory.filter(item =>
    item.name.toLowerCase().includes(uploadSearch.toLowerCase())
  );

  // 過濾結果歷史
  const filteredResultHistory = resultHistory.filter(item =>
    item.question.toLowerCase().includes(resultSearch.toLowerCase()) ||
    item.data.toLowerCase().includes(resultSearch.toLowerCase())
  );

  // 切換選擇狀態
  const toggleUploadSelection = (id) => {
    setUploadHistory(prev => prev.map(item =>
      item.id === id ? { ...item, selected: !item.selected } : item
    ));
  };

  const toggleResultSelection = (id) => {
    setResultHistory(prev => prev.map(item =>
      item.id === id ? { ...item, selected: !item.selected } : item
    ));
  };

  // 刪除選中的項目
  const deleteSelectedUploads = () => {
    setUploadHistory(prev => prev.filter(item => !item.selected));
  };

  const deleteSelectedResults = () => {
    setResultHistory(prev => prev.filter(item => !item.selected));
  };

  return (
    <div 
      className="flex min-h-screen w-screen"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
      <Sidebar />
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div 
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm"
          style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
        >
          <span className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]" style={{ fontFamily: "'Comic Sans MS', cursive", letterSpacing: "0.12em" }}>
            CODE DANCE
          </span>
        </div>
        
        <div className="flex-1 flex items-center justify-center p-[32px]">
          <div className="max-w-[700px] w-full">
            {/* Account detail section */}
            <div className="mb-[32px]">
              <h2 className="text-[18px] font-semibold mb-[16px] text-black dark:text-gray-100" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
                Account detail
              </h2>
              
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-black dark:text-gray-100">Name:</label>
                <input 
                  type="text" 
                  value={userInfo.name}
                  readOnly
                  className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] bg-gray-100 dark:bg-gray-700 text-black dark:text-gray-100"
                  style={{ borderRadius: '12px' }}
                />
              </div>

              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-black dark:text-gray-100">Email:</label>
                <input 
                  type="email" 
                  value={userInfo.email}
                  readOnly
                  className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] bg-gray-100 dark:bg-gray-700 text-black dark:text-gray-100"
                  style={{ borderRadius: '12px' }}
                />
              </div>

              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-black dark:text-gray-100">Role:</label>
                <input 
                  type="text" 
                  value={userInfo.role}
                  readOnly
                  className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] bg-gray-100 dark:bg-gray-700 text-black dark:text-gray-100"
                  style={{ borderRadius: '12px' }}
                />
              </div>
            </div>
            
            {/* Upload history section */}
            <div className="mb-[32px]">
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-black dark:text-gray-100">Upload history:</label>
                
                {/* 搜尋框 */}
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
                    {filteredUploadHistory.map((item) => (
                      <label key={item.id} className="flex items-center gap-[8px] hover:bg-gray-50 dark:hover:bg-gray-700 p-[4px] rounded-lg">
                        <input 
                          type="checkbox" 
                          className="w-[16px] h-[16px] accent-indigo-500 dark:accent-blue-400"
                          checked={item.selected}
                          onChange={() => toggleUploadSelection(item.id)}
                        />
                        <div className="flex-1">
                          <span className="text-[14px] font-medium text-black dark:text-gray-100">{item.name}</span>
                          <span className="text-[12px] text-gray-500 dark:text-gray-400 ml-[8px]">({item.date})</span>
                        </div>
                      </label>
                    ))}
                    {filteredUploadHistory.length === 0 && (
                      <div className="text-[14px] text-gray-500 dark:text-gray-400 text-center py-[16px]">
                        {uploadSearch ? "No files found" : "No uploaded files"}
                      </div>
                    )}
                  </div>
                </div>
                <button 
                  onClick={deleteSelectedUploads}
                  disabled={!uploadHistory.some(item => item.selected)}
                  className="mt-[12px] bg-[#aab4f8] dark:bg-gray-700 px-[24px] py-[8px] rounded-lg text-[14px] font-medium hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50 disabled:cursor-not-allowed text-black dark:text-gray-100"
                >
                  Delete Selected
                </button>
              </div>
            </div>
            
            {/* Result history section */}
            <div className="mb-[32px]">
              <div className="mb-[16px]">
                <label className="block text-[14px] mb-[8px] text-black dark:text-gray-100">Result history:</label>
                
                {/* 搜尋框 */}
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
                    {filteredResultHistory.map((item) => (
                      <label key={item.id} className="flex items-center gap-[8px] hover:bg-gray-50 dark:hover:bg-gray-700 p-[4px] rounded-lg">
                        <input 
                          type="checkbox" 
                          className="w-[16px] h-[16px] accent-indigo-500 dark:accent-blue-400"
                          checked={item.selected}
                          onChange={() => toggleResultSelection(item.id)}
                        />
                        <div className="flex-1">
                          <div className="text-[14px] font-medium text-black dark:text-gray-100">{item.question}</div>
                          <div className="text-[12px] text-gray-600 dark:text-gray-300">Used data: {item.data}</div>
                          <div className="text-[12px] text-gray-500 dark:text-gray-400">{item.date}</div>
                        </div>
                      </label>
                    ))}
                    {filteredResultHistory.length === 0 && (
                      <div className="text-[14px] text-gray-500 dark:text-gray-400 text-center py-[16px]">
                        {resultSearch ? "No results found" : "No question history"}
                      </div>
                    )}
                  </div>
                </div>
                <button 
                  onClick={deleteSelectedResults}
                  disabled={!resultHistory.some(item => item.selected)}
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
