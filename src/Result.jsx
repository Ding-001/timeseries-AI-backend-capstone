import { useLocation, useNavigate } from "react-router-dom";
import { useUser } from "./UserContext";

export default function Result() {
  const location = useLocation();
  const navigate = useNavigate();
  const question = location.state?.question ?? "";
  const useApi = location.state?.useApi ?? false;
  const { isDarkMode } = useUser();

  return (
    <div 
      className="min-h-screen w-screen flex flex-col"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
      {/* 上方Title */}
              <div 
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm"
          style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
        >
        <span
          className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]"
          style={{ fontFamily: "'Comic Sans MS', cursive" }}
        >
          CODE DANCE
        </span>
      </div>
      {/* 主內容 */}
      <div className="flex-1 flex flex-col items-center justify-center">
        <div className="bg-[#fef4dd] dark:bg-gray-800 rounded-2xl p-[40px] shadow-md w-[600px] max-w-[95vw] text-center border border-yellow-200 dark:border-gray-700"
             style={{ fontFamily: "'Comic Sans MS', cursive" }}>
          <h2 className="text-3xl mb-[20px] font-bold text-black dark:text-gray-100">Result</h2>
          <div className="mb-[12px] text-lg text-gray-700 dark:text-gray-300">Your question:</div>
          <div className="mb-[24px] text-xl font-semibold text-black dark:text-gray-100">{question}</div>
          <div className="mb-[8px] text-gray-700 dark:text-gray-300">
            使用API資料：{useApi ? "是" : "否"}
          </div>
          <div className="mb-[24px] text-gray-500 dark:text-gray-400">（這裡可以顯示AI答案或API結果）</div>
          <button
            className="px-[28px] py-[8px] bg-[#aab4f8] dark:bg-blue-600 rounded-xl border border-black dark:border-gray-400 font-bold hover:bg-[#90a3f8] dark:hover:bg-blue-500 transition text-black dark:text-gray-100"
            onClick={() => navigate("/ask")}
          >
            Ask another question
          </button>
        </div>
      </div>
    </div>
  );
}
