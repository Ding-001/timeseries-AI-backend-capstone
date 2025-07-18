import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import Result from "./Result";
import { askQuestionAPI } from "./api";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [useApi, setUseApi] = useState(false);
  const [selectedModel, setSelectedModel] = useState("gpt-3.5-turbo");
  const [isAnimating, setIsAnimating] = useState(false);
  const [showResult, setShowResult] = useState(false);
  
  // 對話歷史狀態
  const [conversations, setConversations] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [currentUseApi, setCurrentUseApi] = useState(false);
  const [currentSelectedModel, setCurrentSelectedModel] = useState("gpt-3.5-turbo");
  const navigate = useNavigate();
  const { isDarkMode, fileId } = useUser(); // 從全局狀態獲取fileId
  const conversationEndRef = useRef(null);

  // 可用模型列表
  const availableModels = [
    { value: "gpt-3.5-turbo", label: "GPT-3.5 Turbo" },
    { value: "gpt-4", label: "GPT-4" },
    { value: "gpt-4-turbo", label: "GPT-4 Turbo" },
    { value: "gpt-4o", label: "GPT-4o" },
    { value: "gpt-4o-mini", label: "GPT-4o Mini" }
  ];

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

  const addNewConversation = async (question, useApi, model) => {
    // 添加新的對話到歷史中，先顯示載入狀態
    const newConversation = {
      question,
      useApi,
      model,
      isLoading: true,
      answer: "",
      error: ""
    };
    
    setConversations(prev => [...prev, newConversation]);
    
    try {
      let answer = "";
      
      if (fileId && useApi) {
        console.log('Calling API with question:', question, 'fileId:', fileId, 'model:', model);
        const response = await askQuestionAPI(question, fileId, model);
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
    const submittedModel = selectedModel;
    
    // 立即清空輸入框
    setQuestion("");
    setUseApi(false);
    setSelectedModel("gpt-3.5-turbo");
    
    // 開始動畫
    setIsAnimating(true);
    
    // 動畫結束後顯示結果並添加對話
    setTimeout(() => {
      setShowResult(true);
      setIsAnimating(false);
      addNewConversation(submittedQuestion, submittedUseApi, submittedModel);
    }, 1200);
  };

  const handleContinueConversation = (e) => {
    e?.preventDefault();
    if (!currentQuestion.trim()) {
      return;
    }
    
    const question = currentQuestion;
    const useApi = currentUseApi;
    const model = currentSelectedModel;
    
    // 清空輸入框
    setCurrentQuestion("");
    setCurrentUseApi(false);
    setCurrentSelectedModel("gpt-3.5-turbo");
    
    // 添加新對話
    addNewConversation(question, useApi, model);
  };

  const handleStartNewConversation = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(false);
    setSelectedModel("gpt-3.5-turbo");
    setCurrentQuestion("");
    setCurrentUseApi(false);
    setCurrentSelectedModel("gpt-3.5-turbo");
    setIsAnimating(false);
  };

  // 緊急重置功能 - 如果狀態卡住了
  const handleEmergencyReset = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(false);
    setSelectedModel("gpt-3.5-turbo");
    setCurrentQuestion("");
    setCurrentUseApi(false);
    setCurrentSelectedModel("gpt-3.5-turbo");
    setIsAnimating(false);
  };

  return (
    <div className="flex min-h-screen w-screen relative app-background">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="min-h-screen flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card">
          <span
            className="tech-title font-bold tracking-widest text-[22px] tech-float"
            style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif", letterSpacing: "0.12em" }}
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
              className="text-center light-text-backdrop"
              style={{
                transform: isAnimating ? 'translateY(-150px)' : 'translateY(0)',
                opacity: isAnimating ? 0.3 : 1,
                transition: 'all 1000ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
              }}
            >
              <h2
                className="text-4xl font-normal mb-[12px] text-tech-cyan-400 tech-title tech-float"
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                Ask&nbsp; me&nbsp; a&nbsp; Question
              </h2>
              <div 
                className="text-tech-cyan-300/80 mb-[8px] text-lg tech-pulse" 
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                example:
              </div>
              <div 
                className="text-white/70 mb-[28px]" 
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                "What are the sales trends over the past 3 months?"<br />
                "Will inventory run low next week?"
              </div>
              
              {/* 科技感問題輸入框 */}
              <form 
                onSubmit={handleSubmit}
                className="flex items-center justify-center mb-[32px]"
              >
                <div 
                  className="flex w-[500px] max-w-[95vw] tech-glass-card rounded-3xl overflow-hidden tech-border"
                  style={{
                    transform: isAnimating ? 'scale(0.9)' : 'scale(1)',
                    filter: isAnimating ? 'blur(1px)' : 'blur(0px)',
                    transition: 'all 800ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
                  }}
                >
                  <input
                    type="text"
                    className="flex-1 py-[12px] pl-[24px] pr-[16px] text-xl tech-input focus:outline-none focus:ring-2 focus:ring-tech-cyan-400 bg-transparent"
                    placeholder="Type your question here"
                    value={question}
                    onChange={e => setQuestion(e.target.value)}
                    disabled={isAnimating}
                    style={{ 
                      fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      border: 'none',
                      borderRadius: '24px 0 0 24px'
                    }}
                  />
                  <button
                    type="submit"
                    className="flex items-center justify-center tech-button px-[20px] py-[12px] transition-all duration-300 tech-glow"
                    disabled={isAnimating || !question.trim()}
                    style={{ 
                      borderRadius: '0 24px 24px 0',
                      transform: isAnimating ? 'rotate(45deg)' : 'rotate(0deg)',
                      minHeight: '48px',
                      opacity: (isAnimating || !question.trim()) ? 0.5 : 1
                    }}
                  >
                    <svg width="26" height="26" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" viewBox="0 0 24 24">
                      <path d="M22 2L11 13"></path>
                      <path d="M22 2L15 22L11 13L2 9L22 2Z"></path>
                    </svg>
                  </button>
                </div>
              </form>
              
              {/* 科技感 checkbox 和 model 選擇 */}
              <div 
                className="flex flex-col items-center justify-center gap-[12px] mt-[8px]" 
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                <div className="flex items-center gap-[12px]">
                  <input
                    type="checkbox"
                    id="useapi"
                    className="w-[24px] h-[24px] accent-tech-cyan-400 border-2 border-tech-cyan-400 rounded-lg tech-glow"
                    checked={useApi}
                    onChange={e => setUseApi(e.target.checked)}
                    disabled={isAnimating}
                    style={{ verticalAlign: "middle" }}
                  />
                  <label htmlFor="useapi" className="text-xl text-white/90 hover:text-tech-cyan-400 transition-colors cursor-pointer">
                    Using API data
                  </label>
                </div>
                
                {/* 模型選擇下拉選單 */}
                <div className="flex items-center gap-[12px]">
                  <label htmlFor="model-select" className="text-lg text-white/90 hover:text-tech-cyan-400 transition-colors">
                    Model:
                  </label>
                  <select
                    id="model-select"
                    className="px-[12px] py-[6px] bg-slate-800/80 border border-tech-cyan-400/50 rounded-lg text-tech-cyan-400 tech-glow focus:outline-none focus:ring-2 focus:ring-tech-cyan-400 backdrop-blur-sm"
                    value={selectedModel}
                    onChange={e => setSelectedModel(e.target.value)}
                    disabled={isAnimating}
                    style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
                  >
                    {availableModels.map(model => (
                      <option key={model.value} value={model.value} className="bg-slate-800 text-tech-cyan-400">
                        {model.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              
              {/* 科技感 Reset 按鈕 */}
              <div 
                className="flex justify-center mt-[16px]"
                style={{ 
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
                <button
                  onClick={handleEmergencyReset}
                  className="px-4 py-2 tech-glass-card hover:bg-tech-cyan-400/20 text-tech-cyan-400 hover:text-tech-cyan-300 text-sm rounded-xl transition-all duration-300 tech-glow border border-tech-cyan-400/30"
                  title="Reset if interface gets stuck"
                  style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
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
              currentSelectedModel={currentSelectedModel}
              setCurrentSelectedModel={setCurrentSelectedModel}
              availableModels={availableModels}
              onContinueConversation={handleContinueConversation}
            />
            <div ref={conversationEndRef} />
          </div>

          {/* 科技感加載動畫覆蓋層 */}
          {isAnimating && (
            <div 
              className="absolute inset-0 z-50 flex items-center justify-center tech-bg-blur"
              style={{
                backdropFilter: 'blur(8px)',
                WebkitBackdropFilter: 'blur(8px)'
              }}
            >
              <div className="flex flex-col items-center">
                <div className="relative">
                  {/* 外圈科技感旋轉 */}
                  <div className="w-20 h-20 border-4 border-tech-cyan-400/30 rounded-full"></div>
                  <div className="absolute inset-0 w-20 h-20 border-4 border-tech-cyan-400 border-t-transparent rounded-full animate-spin tech-glow"></div>
                  {/* 內圈脈衝 */}
                  <div className="absolute inset-2 w-16 h-16 border-2 border-tech-cyan-300/50 rounded-full tech-pulse"></div>
                </div>
                <div 
                                  className="mt-6 text-lg font-medium text-tech-cyan-400 tech-title"
                style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif" }}
                >
                  Processing your question...
                </div>
              </div>
            </div>
          )}
        </div>

        {/* 底部科技感輸入框 - 只在顯示結果時出現 */}
        {showResult && (
          <div className="w-full border-t border-tech-cyan-400/30 transition-all duration-300 ease-out tech-glass-card">
            <div className="flex items-center justify-center px-4 py-4 my-[10px]">
              <div className="flex justify-center">
                <button
                  className="px-[32px] py-[10px] tech-button rounded-xl font-bold hover:scale-105 transition-all duration-300 tech-glow"
                  onClick={handleStartNewConversation}
                  disabled={isAnimating}
                  style={{
                    fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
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
