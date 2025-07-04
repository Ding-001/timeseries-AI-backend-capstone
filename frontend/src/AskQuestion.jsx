import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import Result from "./Result";
import { askQuestionAPI } from "./api";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [useApi, setUseApi] = useState(false);
  const [isAnimating, setIsAnimating] = useState(false);
  const [showResult, setShowResult] = useState(false);
  const [submittedQuestion, setSubmittedQuestion] = useState("");
  const [submittedUseApi, setSubmittedUseApi] = useState(false);
  const [newQuestion, setNewQuestion] = useState("");
  const [newUseApi, setNewUseApi] = useState(false);
  const [showBottomInput, setShowBottomInput] = useState(false);
  const [isResultAnimating, setIsResultAnimating] = useState(false);
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const { isDarkMode, fileId } = useUser(); // 从全局状态获取fileId

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!question.trim()) return;
    if (isAnimating) return; // 防止重复点击
    
    console.log('Starting animation...'); // 调试信息
    
    // 保存提交的问题
    setSubmittedQuestion(question);
    setSubmittedUseApi(useApi);
    setError(""); // 清除之前的错误
    
    // 开始动画
    setIsAnimating(true);
    
    try {
      // 如果有文件ID，调用API获取答案
      if (fileId && useApi) {
        console.log('Calling API with question:', question, 'fileId:', fileId);
        const response = await askQuestionAPI(question, fileId);
        setAnswer(response.answer);
        console.log('API response:', response);
      } else {
        // 模拟API调用延迟
        await new Promise(resolve => setTimeout(resolve, 2000));
        setAnswer("这是一个模拟的回答。要获得真实的AI回答，请先上传数据文件并勾选'Using API data'选项。");
      }
    } catch (error) {
      console.error('API call failed:', error);
      setError(error.message);
      setAnswer("抱歉，获取答案时出现错误。请检查网络连接或稍后重试。");
    }
    
    // 动画结束后显示结果
    setTimeout(() => {
      console.log('Showing result...'); // 调试信息
      setShowResult(true);
      setIsAnimating(false);
      
      // 延迟显示底部输入框，创建出现动画
      setTimeout(() => {
        setShowBottomInput(true);
      }, 300);
    }, 1200);
  };

  const handleBottomSubmit = async (e) => {
    e?.preventDefault();
    if (!newQuestion.trim()) return;
    if (isAnimating || isResultAnimating) return;
    
    console.log('Starting result animation...'); // 调试信息
    
    // 隐藏底部输入框，开始 Result 动画
    setShowBottomInput(false);
    setIsResultAnimating(true);
    setIsAnimating(true);
    setError(""); // 清除之前的错误
    
    // 延迟更新问题内容，让动画先开始
    setTimeout(async () => {
      setSubmittedQuestion(newQuestion);
      setSubmittedUseApi(newUseApi);
      
      try {
        // 如果有文件ID，调用API获取答案
        if (fileId && newUseApi) {
          console.log('Calling API with new question:', newQuestion, 'fileId:', fileId);
          const response = await askQuestionAPI(newQuestion, fileId);
          setAnswer(response.answer);
          console.log('API response:', response);
        } else {
          // 模拟API调用延迟
          await new Promise(resolve => setTimeout(resolve, 2000));
          setAnswer("这是一个模拟的回答。要获得真实的AI回答，请先上传数据文件并勾选'Using API data'选项。");
        }
      } catch (error) {
        console.error('API call failed:', error);
        setError(error.message);
        setAnswer("抱歉，获取答案时出现错误。请检查网络连接或稍后重试。");
      }
      
      // 清空底部输入框
      setNewQuestion("");
      setNewUseApi(false);
    }, 600); // 在动画中期更新内容
    
    // 动画结束后恢复状态
    setTimeout(() => {
      setIsResultAnimating(false);
      setIsAnimating(false);
      
      // 重新显示底部输入框
      setTimeout(() => {
        setShowBottomInput(true);
      }, 300);
    }, 1200);
  };

  const handleAskAnother = () => {
    setShowResult(false);
    setShowBottomInput(false);
    setIsResultAnimating(false);
    setQuestion("");
    setUseApi(false);
    setNewQuestion("");
    setNewUseApi(false);
    setSubmittedQuestion("");
    setSubmittedUseApi(false);
    setAnswer("");
    setError("");
  };

  return (
    <div 
      className="flex min-h-screen w-screen"
      style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
    >
      <Sidebar />
      <div 
        className="min-h-screen flex-1 flex flex-col"
        style={{ backgroundColor: isDarkMode ? '#111827' : '#f0f0ff' }}
      >
        {/* 上方Title欄 */}
        <div 
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm"
          style={{ backgroundColor: isDarkMode ? '#1f2937' : '#aab4f8' }}
        >
          <span
            className="text-black dark:text-gray-100 font-bold tracking-widest italic text-[22px]"
            style={{ fontFamily: "'Comic Sans MS', cursive", letterSpacing: "0.12em" }}
          >
            CODE DANCE
          </span>
        </div>

        {/* 主內容 */}
        <div className="flex-1 flex flex-col items-center justify-center relative overflow-hidden">
          {/* Ask Question 内容 */}
          <div 
            className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-1000 ease-in-out ${
              showResult 
                ? 'transform -translate-x-full opacity-0' 
                : 'transform translate-x-0 opacity-100'
            }`}
          >
            <div 
              className="text-center"
              style={{
                transform: isAnimating ? 'translateY(-150px)' : 'translateY(0)',
                opacity: isAnimating ? 0.3 : 1,
                transition: 'all 1000ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
              }}
            >
              <h2
                className="text-4xl font-normal mb-[12px] text-black dark:text-gray-100"
                style={{ 
                  fontFamily: "'Comic Sans MS', cursive",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                Ask&nbsp; me&nbsp; a&nbsp; Question
              </h2>
              <div 
                className="text-gray-500 dark:text-gray-400 mb-[8px] text-lg" 
                style={{ 
                  fontFamily: "'Comic Sans MS', cursive",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                example:
              </div>
              <div 
                className="text-gray-500 dark:text-gray-400 mb-[28px]" 
                style={{ 
                  fontFamily: "'Comic Sans MS', cursive",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                "What are the sales trends over the past 3 months?"<br />
                "Will inventory run low next week?"
              </div>
              {/* 問題輸入框 */}
              <div className="flex items-center justify-center mb-[32px]">
                <div 
                  className="flex w-[500px] max-w-[95vw]"
                  style={{
                    transform: isAnimating ? 'scale(0.9)' : 'scale(1)',
                    filter: isAnimating ? 'blur(1px)' : 'blur(0px)',
                    transition: 'all 800ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
                  }}
                >
                  <input
                    type="text"
                    className="flex-1 py-[12px] pl-[24px] pr-[16px] text-xl border border-black dark:border-gray-400 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 dark:focus:ring-blue-400 bg-white dark:bg-gray-800 text-black dark:text-gray-100"
                    placeholder="Type your question here"
                    value={question}
                    onChange={e => setQuestion(e.target.value)}
                    onKeyDown={e => e.key === 'Enter' && handleSubmit(e)}
                    disabled={isAnimating}
                    style={{ 
                      fontFamily: "'Comic Sans MS', cursive",
                      borderRadius: '20px 0 0 20px'
                    }}
                  />
                  <button
                    type="button"
                    className="flex items-center justify-center bg-[#aab4f8] dark:bg-gray-700 border border-black dark:border-gray-400 border-l-0 px-[20px] py-[0px] hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition"
                    onClick={handleSubmit}
                    disabled={isAnimating}
                    tabIndex={-1}
                    style={{ 
                      lineHeight: 0,
                      borderRadius: '0 20px 20px 0',
                      transform: isAnimating ? 'rotate(45deg)' : 'rotate(0deg)',
                      transition: 'transform 600ms cubic-bezier(0.4, 0, 0.2, 1)'
                    }}
                  >
                    <svg width="26" height="26" fill="none" stroke="black" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24" className="dark:text-gray-100">
                      <path d="M22 2L11 13"></path>
                      <path d="M22 2L15 22L11 13L2 9L22 2Z"></path>
                    </svg>
                  </button>
                </div>
              </div>
              {/* checkbox */}
              <div 
                className="flex items-center justify-center gap-[12px] mt-[8px]" 
                style={{ 
                  fontFamily: "'Comic Sans MS', cursive",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                <input
                  type="checkbox"
                  id="useapi"
                  className="w-[24px] h-[24px] accent-black dark:accent-blue-400 border-[8px] border-black dark:border-gray-400 rounded-lg"
                  checked={useApi}
                  onChange={e => setUseApi(e.target.checked)}
                  disabled={isAnimating}
                  style={{ verticalAlign: "middle" }}
                />
                <label htmlFor="useapi" className="text-xl text-black dark:text-gray-100">Using API data</label>
              </div>
            </div>
          </div>

          {/* Result 内容 - 使用导入的 Result 组件 */}
          <div 
            className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-1000 ease-in-out ${
              showResult 
                ? 'transform translate-x-0 opacity-100' 
                : 'transform translate-x-full opacity-0'
            }`}
          >
            <Result
              question={submittedQuestion}
              useApi={submittedUseApi}
              onAskAnother={handleAskAnother}
              isAnimating={isResultAnimating}
              answer={answer}
              error={error}
            />
          </div>

          {/* 加载动画覆盖层 */}
          {isAnimating && (
            <div 
              className="absolute inset-0 z-50 flex items-center justify-center"
              style={{
                backgroundColor: isDarkMode ? 'rgba(17, 24, 39, 0.8)' : 'rgba(240, 240, 255, 0.8)',
                backdropFilter: 'blur(2px)'
              }}
            >
              <div className="flex flex-col items-center">
                <div 
                  className="w-20 h-20 border-8 border-blue-500 border-t-transparent rounded-full animate-spin mb-6"
                ></div>
                <div 
                  className="text-lg font-medium text-black dark:text-gray-100"
                  style={{ fontFamily: "'Comic Sans MS', cursive" }}
                >
                  Processing your question...
                </div>
              </div>
            </div>
          )}
        </div>

        {/* 底部输入框 - 只在显示结果时出现 */}
        {showResult && (
          <div 
            className={`w-full border-t border-[#888] dark:border-gray-600 transition-all duration-700 ease-out ${
              showBottomInput 
                ? 'transform translate-y-0 opacity-100' 
                : 'transform translate-y-full opacity-0'
            }`}
            style={{ 
              paddingTop: '16px',
              paddingBottom: '16px'
            }}
          >
            <div className="flex items-center justify-center px-4">
              <div className="flex w-[500px] max-w-[95vw] items-center gap-3">
                <input
                  type="text"
                  className="flex-1 py-[10px] pl-[20px] pr-[16px] text-lg border border-black dark:border-gray-400 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 dark:focus:ring-blue-400 bg-white dark:bg-gray-800 text-black dark:text-gray-100"
                  placeholder="Ask another question..."
                  value={newQuestion}
                  onChange={e => setNewQuestion(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && handleBottomSubmit(e)}
                  disabled={isAnimating || isResultAnimating}
                  style={{ 
                    fontFamily: "'Comic Sans MS', cursive",
                    borderRadius: '16px 0 0 16px'
                  }}
                />
                <button
                  type="button"
                  className="flex items-center justify-center bg-[#90a3f8] dark:bg-gray-700 border border-black dark:border-gray-400 border-l-0 px-[16px] py-[10px] hover:bg-[#7a91f8] dark:hover:bg-gray-600 transition"
                  onClick={handleBottomSubmit}
                  disabled={isAnimating || isResultAnimating}
                  style={{ 
                    borderRadius: '0 16px 16px 0'
                  }}
                >
                  <svg width="20" height="20" fill="none" stroke="black" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24" className="dark:text-gray-100">
                    <path d="M22 2L11 13"></path>
                    <path d="M22 2L15 22L11 13L2 9L22 2Z"></path>
                  </svg>
                </button>
                <div className="flex items-center gap-[8px]" style={{ fontFamily: "'Comic Sans MS', cursive" }}>
                  <input
                    type="checkbox"
                    id="newuseapi"
                    className="w-[20px] h-[20px] accent-black dark:accent-blue-400 border-[6px] border-black dark:border-gray-400 rounded"
                    checked={newUseApi}
                    onChange={e => setNewUseApi(e.target.checked)}
                    disabled={isAnimating || isResultAnimating}
                  />
                  <label htmlFor="newuseapi" className="text-sm text-black dark:text-gray-100">API</label>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
