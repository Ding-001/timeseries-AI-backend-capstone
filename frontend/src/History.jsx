import React, { useState, useEffect } from "react";
import Sidebar from "./Sidebar";
import { 
  getChatHistoryAPI, 
  deleteChatHistoryAPI, 
  batchDeleteChatHistoryAPI, 
  clearAllChatHistoryAPI 
} from "./api";

export default function History() {
  const [uploadSearch, setUploadSearch] = useState("");
  const [uploadHistory, setUploadHistory] = useState([
    // 硬编码的上传历史数据 (no backend) - 后端还没有获取用户上传文件列表的API
    { id: 1, name: "Sales_Data_2024.csv", date: "2024-01-15", selected: false },
    { id: 2, name: "Customer_Info.xlsx", date: "2024-01-20", selected: false },
    { id: 3, name: "Inventory_Report.csv", date: "2024-01-25", selected: false },
    { id: 4, name: "Financial_Data.xlsx", date: "2024-02-01", selected: false },
  ]);

  const [resultSearch, setResultSearch] = useState("");
  const [resultHistory, setResultHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalRecords, setTotalRecords] = useState(0);
  const pageSize = 20;

  // 加载聊天历史记录
  const loadChatHistory = async (page = 1, search = "") => {
    setLoading(true);
    setError("");
    
    console.log('🔄 Loading chat history...', { page, search, pageSize });
    
    try {
      const response = await getChatHistoryAPI(page, pageSize, search || null);
      
      console.log('📡 Raw API response:', response);
      
      // 转换API响应数据格式以匹配UI组件的期望格式
      const formattedHistory = response.items.map(item => ({
        id: item.id,
        question: item.question,
        answer: item.answer,
        data: "AI Analysis", 
        date: new Date(item.created_at).toLocaleDateString(),
        selected: false
      }));
      
      setResultHistory(formattedHistory);
      setCurrentPage(response.page);
      setTotalPages(response.total_pages);
      setTotalRecords(response.total);
      
      console.log('✅ Chat history loaded:', {
        page: response.page,
        total: response.total,
        items: formattedHistory.length
      });
    } catch (err) {
      console.error('❌ Failed to load chat history:', err.message);
      
      let errorMessage = "Failed to load chat history. ";
      if (err.message.includes('Authentication failed')) {
        errorMessage += "Please login again.";
      } else if (err.message.includes('404') || err.message.includes('Not Found')) {
        errorMessage += "History API not found. Check if backend is running.";
      } else if (err.message.includes('fetch')) {
        errorMessage += "Cannot connect to server. Check if backend is running.";
      } else {
        errorMessage += `Error: ${err.message}`;
      }
      
      setError(errorMessage);
      setResultHistory([]);
      setCurrentPage(1);
      setTotalPages(1);
      setTotalRecords(0);
    } finally {
      setLoading(false);
    }
  };

  // 组件加载时获取历史记录
  useEffect(() => {
    loadChatHistory(1, "");
  }, []);

  // 搜索功能
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (resultSearch !== undefined) {
        loadChatHistory(1, resultSearch);
      }
    }, 500); // 防抖：500ms后执行搜索

    return () => clearTimeout(timeoutId);
  }, [resultSearch]);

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
  
  // 删除选中的聊天历史记录
  const deleteResults = async () => {
    const selectedIds = resultHistory.filter(item => item.selected).map(item => item.id);
    if (selectedIds.length === 0) return;

    setLoading(true);
    setError("");
    
    console.log('🗑️ Deleting selected chat history:', selectedIds);
    
    try {
      let response;
      if (selectedIds.length === 1) {
        response = await deleteChatHistoryAPI(selectedIds[0]);
      } else {
        response = await batchDeleteChatHistoryAPI(selectedIds);
      }
      
      console.log('✅ Delete response:', response);
      
      // 重新加载当前页面的数据
      await loadChatHistory(currentPage, resultSearch);
      
    } catch (err) {
      console.error('❌ Failed to delete chat history:', {
        error: err.message,
        stack: err.stack,
        selectedIds
      });
      
      let errorMessage = "Failed to delete chat history. ";
      if (err.message.includes('Authentication failed')) {
        errorMessage += "Please login again.";
      } else if (err.message.includes('404')) {
        errorMessage += "Records not found or already deleted.";
      } else {
        errorMessage += `Error: ${err.message}`;
      }
      
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  // 清空所有聊天历史记录
  const clearAllResults = async () => {
    if (!window.confirm("Are you sure you want to clear all chat history? This action cannot be undone.")) {
      return;
    }

    setLoading(true);
    setError("");
    
    console.log('🗑️ Starting to clear all chat history...');
    
    try {
      const response = await clearAllChatHistoryAPI();
      console.log('✅ Clear all response:', response);
      
      // 重新加载数据
      await loadChatHistory(1, "");
      
    } catch (err) {
      console.error('❌ Failed to clear all chat history:', {
        error: err.message,
        stack: err.stack,
        name: err.name
      });
      
      let errorMessage = "Failed to clear all chat history. ";
      if (err.message.includes('Authentication failed')) {
        errorMessage += "Please login again.";
      } else if (err.message.includes('404')) {
        errorMessage += "API endpoint not found.";
      } else if (err.message.includes('400')) {
        errorMessage += "Invalid request format.";
      } else {
        errorMessage += `Error: ${err.message}`;
      }
      
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  // 分页处理
  const handlePageChange = async (newPage) => {
    if (newPage >= 1 && newPage <= totalPages) {
      await loadChatHistory(newPage, resultSearch);
    }
  };

  const filteredUpload = uploadHistory.filter((item) =>
    item.name.toLowerCase().includes(uploadSearch.toLowerCase())
  );
  
  // 对于结果历史，我们使用API已经过滤的数据，不需要前端再次过滤
  const filteredResult = resultHistory;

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
              <h2 className="text-[18px] font-semibold mb-[16px] text-tech-cyan-400" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>Upload history (no backend)</h2>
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
              <div className="flex justify-between items-center mb-[16px]">
                <h2 className="text-[18px] font-semibold text-tech-cyan-400" style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}>
                  Result history ({totalRecords} records)
                </h2>
                {totalRecords > 0 && (
                  <button
                    onClick={clearAllResults}
                    disabled={loading}
                    className="bg-red-500 hover:bg-red-600 disabled:bg-red-300 text-white px-[16px] py-[4px] rounded-lg text-[12px] font-medium transition"
                  >
                    Clear All
                  </button>
                )}
              </div>
              
              {/* 错误提示 */}
              {error && (
                <div className="mb-[8px] p-[8px] bg-red-100 dark:bg-red-900 border border-red-300 dark:border-red-700 rounded-lg text-red-700 dark:text-red-300 text-[14px]">
                  {error}
                </div>
              )}
              
              <input
                type="text"
                placeholder="Search questions or answers..."
                value={resultSearch}
                onChange={(e) => setResultSearch(e.target.value)}
                disabled={loading}
                className="w-[96%] border border-gray-300 dark:border-gray-600 px-[12px] py-[8px] text-[14px] mb-[8px] bg-white dark:bg-gray-800 text-black dark:text-gray-100 placeholder-gray-500 dark:placeholder-gray-400 disabled:opacity-50"
                style={{ borderRadius: '12px' }}
              />
              
              <div className="border border-gray-300 dark:border-gray-600 p-[16px] bg-white dark:bg-gray-800 min-h-[200px]" style={{ borderRadius: '12px' }}>
                {loading ? (
                  <div className="flex items-center justify-center py-[32px]">
                    <div className="text-[14px] text-gray-500 dark:text-gray-400">Loading chat history...</div>
                  </div>
                ) : (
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
                          <div className="text-[14px] font-medium text-black dark:text-gray-100 mb-[2px]">{item.question}</div>
                          <div className="text-[12px] text-gray-600 dark:text-gray-300 mb-[2px] line-clamp-2">
                            Answer: {item.answer ? item.answer.substring(0, 150) + (item.answer.length > 150 ? '...' : '') : 'N/A'}
                          </div>
                          <div className="text-[12px] text-gray-500 dark:text-gray-400">
                            Used data: {item.data} • {item.date}
                          </div>
                        </div>
                      </label>
                    ))}
                    {filteredResult.length === 0 && !loading && (
                      <div className="text-[14px] text-gray-500 dark:text-gray-400 text-center py-[16px]">
                        {resultSearch ? "No results found" : "No question history"}
                      </div>
                    )}
                  </div>
                )}
              </div>
              
              {/* 分页控件 */}
              {totalPages > 1 && (
                <div className="flex items-center justify-between mt-[12px] text-[14px]">
                  <div className="text-gray-500 dark:text-gray-400">
                    Page {currentPage} of {totalPages}
                  </div>
                  <div className="flex gap-[8px]">
                    <button
                      onClick={() => handlePageChange(currentPage - 1)}
                      disabled={currentPage <= 1 || loading}
                      className="px-[12px] py-[4px] bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition"
                    >
                      Previous
                    </button>
                    <button
                      onClick={() => handlePageChange(currentPage + 1)}
                      disabled={currentPage >= totalPages || loading}
                      className="px-[12px] py-[4px] bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-300 dark:hover:bg-gray-600 disabled:opacity-50 disabled:cursor-not-allowed transition"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
              
              <div className="flex gap-[8px] mt-[12px]">
                <button
                  onClick={deleteResults}
                  disabled={!resultHistory.some((i) => i.selected) || loading}
                  className="bg-[#aab4f8] dark:bg-gray-700 px-[24px] py-[8px] rounded-lg text-[14px] font-medium hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition disabled:opacity-50 disabled:cursor-not-allowed text-black dark:text-gray-100"
                >
                  Delete Selected
                </button>
                <button
                  onClick={() => loadChatHistory(currentPage, resultSearch)}
                  disabled={loading}
                  className="bg-tech-cyan-400 hover:bg-tech-cyan-500 disabled:bg-tech-cyan-300 text-white px-[24px] py-[8px] rounded-lg text-[14px] font-medium transition"
                >
                  {loading ? 'Refreshing...' : 'Refresh'}
                </button>
              </div>
            </div>

            </div>
          </div>
        </div>
      </div>
    </div>
  );
}