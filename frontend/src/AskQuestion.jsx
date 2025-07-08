import { useState, useEffect, useRef } from "react";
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
  
  // 對話歷史狀態
  const [conversations, setConversations] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [currentUseApi, setCurrentUseApi] = useState(false);
  const navigate = useNavigate();
  const { isDarkMode, fileId } = useUser(); // 從全局狀態獲取fileId
  const conversationEndRef = useRef(null);

  // 滾動引用（主要由Result組件處理滾動）
  const scrollToBottom = () => {
    // 延遲滾動，讓Result組件的滾動先執行
    setTimeout(() => {
      conversationEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, 300);
  };

  // 當conversations變化時觸發滾動（與Result組件配合）
  useEffect(() => {
    if (conversations.length > 0) {
      scrollToBottom();
    }
  }, [conversations]);

  const addNewConversation = async (question, useApi) => {
    // 添加新的對話到歷史中，先顯示載入狀態
    const newConversation = {
      question,
      useApi,
      isLoading: true,
      answer: "",
      error: ""
    };
    
    setConversations(prev => [...prev, newConversation]);
    
    try {
      let answer = "";
      
      if (fileId && useApi) {
        console.log('Calling API with question:', question, 'fileId:', fileId);
        const response = await askQuestionAPI(question, fileId);
        answer = response.answer;
      } else {
        // 模擬API調用延遲
        await new Promise(resolve => setTimeout(resolve, 2000));
        answer = "This is a simulated response. To get real AI answers, please upload a data file and check 'Using API data' option.";
      }
      
      // 更新對話的回答
      setConversations(prev => 
        prev.map((conv, index) => 
          index === prev.length - 1 
            ? { ...conv, isLoading: false, answer }
            : conv
        )
      );
      
    } catch (error) {
      console.error('API call failed:', error);
      
      // 更新對話的錯誤信息
      setConversations(prev => 
        prev.map((conv, index) => 
          index === prev.length - 1 
            ? { 
                ...conv, 
                isLoading: false, 
                error: error.message,
                answer: "Sorry, an error occurred while getting the answer. Please check your network connection or try again later."
              }
            : conv
        )
      );
    }
  };

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!question.trim()) {
      return;
    }
    if (isAnimating) {
      return;
    }
    
    // 保存當前問題
    const submittedQuestion = question;
    const submittedUseApi = useApi;
    
    // 立即清空輸入框
    setQuestion("");
    setUseApi(false);
    
    // 開始動畫
    setIsAnimating(true);
    
    // 動畫結束後顯示結果並添加對話
    setTimeout(() => {
      setShowResult(true);
      setIsAnimating(false);
      addNewConversation(submittedQuestion, submittedUseApi);
    }, 1200);
  };

  const handleContinueConversation = (e) => {
    e?.preventDefault();
    if (!currentQuestion.trim()) {
      return;
    }
    
    const question = currentQuestion;
    const useApi = currentUseApi;
    
    // 清空輸入框
    setCurrentQuestion("");
    setCurrentUseApi(false);
    
    // 添加新對話
    addNewConversation(question, useApi);
  };

  const handleStartNewConversation = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(false);
    setCurrentQuestion("");
    setCurrentUseApi(false);
    setIsAnimating(false);
  };

  // 緊急重置功能 - 如果狀態卡住了
  const handleEmergencyReset = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(false);
    setCurrentQuestion("");
    setCurrentUseApi(false);
    setIsAnimating(false);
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
          className="w-full text-center py-[20px] border-b border-[#888] dark:border-gray-600 shadow-sm relative"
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
              <form 
                onSubmit={handleSubmit}
                className="flex items-center justify-center mb-[32px]"
              >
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
                    disabled={isAnimating}
                    style={{ 
                      fontFamily: "'Comic Sans MS', cursive",
                      borderRadius: '20px 0 0 20px'
                    }}
                  />
                  <button
                    type="submit"
                    className="flex items-center justify-center bg-[#aab4f8] dark:bg-gray-700 border border-black dark:border-gray-400 border-l-0 px-[20px] py-[12px] hover:bg-[#90a3f8] dark:hover:bg-gray-600 transition cursor-pointer"
                    disabled={isAnimating || !question.trim()}
                    style={{ 
                      borderRadius: '0 20px 20px 0',
                      transform: isAnimating ? 'rotate(45deg)' : 'rotate(0deg)',
                      transition: 'all 300ms ease',
                      minHeight: '48px',
                      opacity: (isAnimating || !question.trim()) ? 0.5 : 1
                    }}
                  >
                    <svg width="26" height="26" fill="none" stroke="black" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24" className="dark:text-gray-100">
                      <path d="M22 2L11 13"></path>
                      <path d="M22 2L15 22L11 13L2 9L22 2Z"></path>
                    </svg>
                  </button>
                </div>
              </form>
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
              
              {/* Reset 按鈕 */}
              <div 
                className="flex justify-center mt-[16px]"
                style={{ 
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                <button
                  onClick={handleEmergencyReset}
                  className="px-4 py-2 bg-gray-500 hover:bg-gray-600 text-white text-sm rounded transition"
                  title="Reset if interface gets stuck"
                  style={{ fontFamily: "'Comic Sans MS', cursive" }}
                >
                  Reset Interface
                </button>
              </div>
            </div>
          </div>

          {/* Result 内容 - 使用導入的 Result 組件 */}
          <div 
            className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-1000 ease-in-out ${
              showResult 
                ? 'transform translate-x-0 opacity-100' 
                : 'transform translate-x-full opacity-0'
            }`}
          >
            <Result
              conversations={conversations}
              onStartNewConversation={handleStartNewConversation}
              isAnimating={isAnimating}
              currentQuestion={currentQuestion}
              setCurrentQuestion={setCurrentQuestion}
              currentUseApi={currentUseApi}
              setCurrentUseApi={setCurrentUseApi}
              onContinueConversation={handleContinueConversation}
            />
            <div ref={conversationEndRef} />
          </div>

          {/* 加載動畫覆蓋層 */}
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

        {/* 底部輸入框 - 只在顯示結果時出現 */}
        {showResult && (
          <div 
            className="w-full border-t border-[#888] dark:border-gray-600 transition-all duration-300 ease-out"
            style={{ 
              paddingTop: '16px',
              paddingBottom: '16px'
            }}
          >
            <div className="flex items-center justify-center px-4">
              <div className="flex justify-center">
                <button
                  className="px-[32px] py-[10px] bg-[#aab4f8] dark:bg-blue-600 rounded-xl border border-black dark:border-gray-400 font-bold hover:bg-[#90a3f8] dark:hover:bg-blue-500 transition text-black dark:text-gray-100"
                  onClick={handleStartNewConversation}
                  disabled={isAnimating}
                  style={{
                    fontFamily: "'Comic Sans MS', cursive",
                    opacity: isAnimating ? 0.5 : 1,
                    transition: 'opacity 400ms ease-out'
                  }}
                >
                  Start New Conversation
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
