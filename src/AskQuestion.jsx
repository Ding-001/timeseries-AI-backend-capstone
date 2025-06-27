import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [useApi, setUseApi] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = () => {
    if (!question.trim()) return;
    navigate("/result", { state: { question, useApi } });
  };

  return (
    <div className="flex min-h-screen w-screen bg-[#f0f0ff]">
      <Sidebar />
      {/* 移除這裡的 w-screen，改用 flex-1 讓它自動佔滿剩餘寬度 */}
      <div className="min-h-screen flex-1 bg-[#f0f0ff] flex flex-col">
        {/* 上方Title欄 - 現在會佔滿整個剩餘寬度 */}
        <div className="w-full bg-[#aab4f8] text-center py-[240px] border-b border-[#888] shadow-sm">
          <span
            className="text-black font-bold tracking-widest italic text-2xl"
            style={{ fontFamily: "'Comic Sans MS', cursive", letterSpacing: "0.12em" }}
          >
            CODE DANCE
          </span>
        </div>
        {/* 主內容置中 */}
        <div className="flex-1 flex flex-col items-center justify-center">
          <div className="text-center">
            <h2
              className="text-4xl font-normal mb-[12px]"
              style={{ fontFamily: "'Comic Sans MS', cursive" }}
            >
              Ask&nbsp; me&nbsp; a&nbsp; Question
            </h2>
            <div className="text-gray-500 mb-[8px] text-lg" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
              example:
            </div>
            <div className="text-gray-500 mb-[28px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
              "What are the sales trends over the past 3 months?"<br />
              "Will inventory run low next week?"
            </div>
            {/* 問題輸入框 */}
            <div className="flex items-center justify-center mb-[32px]">
            <div className="flex w-[500px] max-w-[95vw]">
              <input
                type="text"
                className="flex-1 py-[12px] pl-[24px] pr-[16px] text-xl border border-black rounded-l-2xl shadow-sm focus:outline-none"
                placeholder="Type your question here"
                value={question}
                onChange={e => setQuestion(e.target.value)}
                style={{ fontFamily: "'Comic Sans MS', cursive" }}
              />
              <button
                type="button"
                className="flex items-center justify-center bg-[#aab4f8] border border-black border-l-0 rounded-r-2xl px-[20px] py-[0px] hover:bg-[#90a3f8] transition"
                onClick={handleSubmit}
                tabIndex={-1}
                style={{ lineHeight: 0 }}
              >
                <svg width="26" height="26" fill="none" stroke="black" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                  <path d="M22 2L11 13"></path>
                  <path d="M22 2L15 22L11 13L2 9L22 2Z"></path>
                </svg>
              </button>
            </div>
          </div>
            {/* checkbox */}
            <div className="flex items-center justify-center gap-[12px] mt-[8px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
              <input
                type="checkbox"
                id="useapi"
                className="w-[24px] h-[24px] accent-black border-[8px] border-black rounded-md"
                checked={useApi}
                onChange={e => setUseApi(e.target.checked)}
                style={{ verticalAlign: "middle" }}
              />
              <label htmlFor="useapi" className="text-xl">Using API data</label>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
