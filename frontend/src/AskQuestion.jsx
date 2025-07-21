import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import Result from "./Result";
import { askQuestionAPI } from "./api";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [useApi, setUseApi] = useState(true);
  const [isAnimating, setIsAnimating] = useState(false);
  const [showResult, setShowResult] = useState(false);
  
  // 對話歷史狀態
  const [conversations, setConversations] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [currentUseApi, setCurrentUseApi] = useState(true);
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

  // Fix textarea initial height
  useEffect(() => {
    const textareas = document.querySelectorAll('.question-input');
    textareas.forEach(textarea => {
      if (textarea) {
        textarea.style.height = '36px';
        textarea.style.overflowY = 'hidden';
      }
    });
  }, [showResult]);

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
    console.log('handleSubmit called!', e);
    e?.preventDefault();
    if (!question.trim()) {
      console.log('No question entered');
      return;
    }
    if (isAnimating) {
      console.log('Animation in progress');
      return;
    }
    
    console.log('Processing question:', question);
    
    // 保存當前問題
    const submittedQuestion = question;
    const submittedUseApi = useApi;
    
    // 立即清空輸入框
    setQuestion("");
    setUseApi(true);
    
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
    setCurrentUseApi(true);
    
    // 添加新對話
    addNewConversation(question, useApi);
  };

  const handleStartNewConversation = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(true);
    setCurrentQuestion("");
    setCurrentUseApi(true);
    setIsAnimating(false);
    // Reset textarea height
    const textareas = document.querySelectorAll('.question-input');
    textareas.forEach(textarea => {
      textarea.style.height = '2.75rem';
      textarea.style.overflowY = 'hidden';
    });
  };

  // 緊急重置功能 - 如果狀態卡住了
  const handleEmergencyReset = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(true);
    setCurrentQuestion("");
    setCurrentUseApi(true);
    setIsAnimating(false);
    // Reset textarea height
    const textareas = document.querySelectorAll('.question-input');
    textareas.forEach(textarea => {
      textarea.style.height = '2.75rem';
      textarea.style.overflowY = 'hidden';
    });
  };

  return (
    <div className="flex h-screen w-screen relative app-background overflow-hidden">
      {/* 科技感背景覆蓋層 */}
      <div className="absolute inset-0 tech-bg-blur"></div>
      
      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        {/* 科技感標題欄 - 固定在顶部 */}
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card flex-shrink-0">
          <span
            className="tech-title font-bold tracking-widest text-[22px] tech-float"
            style={{ fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif", letterSpacing: "0.12em" }}
          >
            CODE DANCE
          </span>
        </div>

        {/* 可滚动的内容区域 */}
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-y-auto">
            <div className="flex flex-col items-center justify-center relative min-h-full">
            {/* Ask Question 内容 */}
          <div 
            className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-1000 ease-in-out ${
              showResult 
                ? 'transform -translate-x-full opacity-0' 
                : 'transform translate-x-0 opacity-100'
            }`}
          >
            <div 
              className="text-center light-text-backdrop transition-all duration-500 ease-in-out"
              style={{
                transform: isAnimating ? 'translateY(-150px)' : 'translateY(0)',
                opacity: isAnimating ? 0.3 : 1,
                transition: 'all 1000ms cubic-bezier(0.25, 0.46, 0.45, 0.94)',
                width: question.length > 40 ? Math.min(600 + (question.length - 40) * 6, 1000) + 'px' : '600px',
                margin: '0 auto'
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
                className="text-tech-cyan-300/80 mb-[8px] text-lg" 
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out',
                  textShadow: isDarkMode ? '0 2px 4px rgba(0, 0, 0, 0.4)' : '0 1px 3px rgba(0, 0, 0, 0.2)'
                }}
              >
                Example:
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
                className="w-full mx-auto mb-[32px] transition-all duration-500 ease-in-out"
                style={{
                  width: question.length > 40 ? Math.min(500 + (question.length - 40) * 5, 800) + 'px' : '500px'
                }}
              >
                <div 
                  className={`relative flex items-center w-full tech-glass-card tech-border rounded-3xl p-1 question-input-container ${isAnimating ? 'animating' : ''}`}
                >
                  <textarea
                    className="question-input"
                    placeholder="Type your question here"
                    value={question}
                    onChange={e => {
                      setQuestion(e.target.value);
                      
                      // Auto-resize only when necessary
                      const textarea = e.target;
                      const maxHeight = 120;
                      
                      // Auto-resize with smooth animation
                      const adjustHeight = () => {
                        // Save current height
                        const currentHeight = textarea.style.height;
                        
                        // Reset to 0 to get accurate scrollHeight
                        textarea.style.height = '0px';
                        const scrollHeight = textarea.scrollHeight;
                        
                        // Restore current height to enable transition
                        textarea.style.height = currentHeight;
                        
                        // Calculate new height
                        let newHeight;
                        if (!textarea.value.trim()) {
                          newHeight = 36; // Initial height
                        } else {
                          newHeight = Math.min(scrollHeight, maxHeight);
                        }
                        
                        // Use setTimeout to ensure transition works
                        setTimeout(() => {
                          textarea.style.height = newHeight + 'px';
                          // Handle scrollbar
                          textarea.style.overflowY = newHeight >= maxHeight ? 'auto' : 'hidden';
                        }, 0);
                      };
                      
                      requestAnimationFrame(adjustHeight);
                    }}
                    onKeyDown={e => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleSubmit(e);
                      }
                    }}
                    disabled={isAnimating}
                    rows={1}
                  />
                  <button
                    type="submit"
                    className={`question-send-button ${question.trim() && !isAnimating ? 'active-glow' : ''}`}
                    disabled={isAnimating || !question.trim()}
                  >
                    <svg className="w-full h-full" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                      <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" />
                    </svg>
                  </button>
                </div>
              </form>
              
              {/* 科技感 checkbox */}
              <div 
                className="flex items-center justify-center gap-[12px] mt-[8px]" 
                style={{ 
                  fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                  opacity: isAnimating ? 0 : 1,
                  transition: 'opacity 400ms ease-out'
                }}
              >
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
          </div>

          {/* 底部科技感輸入框 - 只在顯示結果時出現，固定在底部 */}
          {showResult && (
            <div className="w-full border-t border-tech-cyan-400/30 transition-all duration-300 ease-out tech-glass-card flex-shrink-0">
              <div className="flex items-center justify-center px-4 py-6 my-[10px]">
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
    </div>
  );
}
