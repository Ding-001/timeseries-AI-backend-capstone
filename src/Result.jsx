import { useLocation, useNavigate } from "react-router-dom";

export default function Result() {
  const location = useLocation();
  const navigate = useNavigate();
  const question = location.state?.question ?? "";
  const useApi = location.state?.useApi ?? false;

  return (
    <div className="min-h-screen w-screen bg-[#f0f0ff] flex flex-col">
      {/* 上方Title */}
      <div className="w-full bg-[#aab4f8] text-center py-[12px] border-b border-[#888] shadow-sm">
        <span
          className="text-black font-bold tracking-widest italic text-2xl"
          style={{ fontFamily: "'Comic Sans MS', cursive" }}
        >
          CODE DANCE
        </span>
      </div>
      {/* 主內容 */}
      <div className="flex-1 flex flex-col items-center justify-center">
        <div className="bg-[#fef4dd] rounded-2xl p-[40px] shadow-md w-[600px] max-w-[95vw] text-center"
             style={{ fontFamily: "'Comic Sans MS', cursive" }}>
          <h2 className="text-3xl mb-[20px] font-bold">Result</h2>
          <div className="mb-[12px] text-lg text-gray-700">Your question:</div>
          <div className="mb-[24px] text-xl font-semibold">{question}</div>
          <div className="mb-[8px] text-gray-700">
            使用API資料：{useApi ? "是" : "否"}
          </div>
          <div className="mb-[24px] text-gray-500">（這裡可以顯示AI答案或API結果）</div>
          <button
            className="px-[28px] py-[8px] bg-[#aab4f8] rounded-xl border border-black font-bold hover:bg-[#90a3f8] transition"
            onClick={() => navigate("/ask")}
          >
            Ask another question
          </button>
        </div>
      </div>
    </div>
  );
}
