import { useUser } from "./UserContext";
import { useEffect, useRef } from "react";

export default function Result({ 
  conversations = [], // 對話歷史陣列 [{question, answer, error, useApi, isLoading}]
  onStartNewConversation, // 開新對話的回調
  isAnimating = false,
  currentQuestion,
  setCurrentQuestion,
  currentUseApi,
  setCurrentUseApi,
  onContinueConversation: handleContinueConversation,
}) {
  const { isDarkMode } = useUser();
  const chatContainerRef = useRef(null);

  // 自動滾動到最新訊息
  useEffect(() => {
    if (chatContainerRef.current) {
      const scrollToBottom = () => {
        chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
      };
      
      // 稍微延遲滾動，確保DOM已更新
      const timer = setTimeout(scrollToBottom, 100);
      return () => clearTimeout(timer);
    }
  }, [conversations]); // 當conversations變化時觸發滾動

  // 當有新問題加載時也滾動
  useEffect(() => {
    if (conversations.length > 0 && chatContainerRef.current) {
      const lastConversation = conversations[conversations.length - 1];
      if (lastConversation.isLoading) {
        const scrollToBottom = () => {
          chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
        };
        const timer = setTimeout(scrollToBottom, 50);
        return () => clearTimeout(timer);
      }
    }
  }, [conversations]);

  return (
    <div 
      className={`result-backdrop w-full max-w-[1100px] max-h-[700px] shadow-md flex flex-col rounded-tech transition-all-800 ${isAnimating ? 'opacity-60 -translate-y-12 scale-98' : 'opacity-100 translate-y-0 scale-100'}`}
    >
      {/* 標題區域 */}
      <div className="p-[20px] border-b border-tech-cyan-400/50">
        <h2 className="text-2xl font-bold text-tech-cyan-400 text-center">
          AI Conversation
        </h2>
      </div>

      {/* 對話歷史區域 */}
      <div 
        ref={chatContainerRef}
        className="flex-1 p-[20px] overflow-y-auto space-y-[16px] chat-container max-h-[600px]"
      >
        {conversations.length === 0 ? (
          <div className="text-center text-tech-cyan-400/70 py-[40px]">
            Start a conversation by asking a question!
          </div>
        ) : (
          conversations.map((conv, index) => (
            <div key={index} className="space-y-[12px]">
              {/* 用戶問題 */}
              <div className="flex justify-end">
                <div 
                  className="max-w-[85%] result-message-user text-white p-[12px] rounded-lg message-bubble-right"
                >
                  <div className="text-sm">
                    {conv.question}
                  </div>
                  {conv.useApi && (
                    <div className="text-xs opacity-75 mt-[4px]">
                      📊 Using API data
                    </div>
                  )}
                </div>
              </div>

              {/* AI 回答 */}
              <div className="flex justify-start">
                <div 
                  className="max-w-[85%] result-message-ai p-[12px] rounded-lg message-bubble-left"
                >
                  {conv.isLoading ? (
                    <div className="flex items-center space-x-[8px]">
                      <div className="w-2 h-2 bg-tech-cyan-400 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-tech-cyan-400 rounded-full animate-bounce animation-delay-100"></div>
                      <div className="w-2 h-2 bg-tech-cyan-400 rounded-full animate-bounce animation-delay-200"></div>
                      <span className="text-sm text-tech-cyan-400 ml-[8px]">AI is thinking...</span>
                    </div>
                  ) : conv.error ? (
                    <div className="text-red-400 text-sm">
                      <strong>Error:</strong> {conv.error}
                    </div>
                  ) : (
                    <div className="text-sm whitespace-pre-wrap leading-[1.5]">
                      {conv.answer}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* 底部輸入框區域 */}
      <div className="p-[20px] border-t border-tech-cyan-400/50">
        <form 
          onSubmit={handleContinueConversation}
          className="flex w-full items-center justify-center gap-3"
        >
          <div className={`relative flex items-center w-full max-w-[500px] tech-glass-card tech-border rounded-3xl p-1 question-input-container ${isAnimating ? 'animating' : ''}`}>
            <input
              type="text"
              className="question-input"
              placeholder="Continue the conversation..."
              value={currentQuestion}
              onChange={e => setCurrentQuestion(e.target.value)}
              disabled={isAnimating}
            />
            <button
              type="submit"
              className={`question-send-button ${currentQuestion.trim() && !isAnimating ? 'active-glow' : ''}`}
              disabled={isAnimating || !currentQuestion.trim()}
            >
              <svg className="w-full h-full" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" />
              </svg>
            </button>
          </div>
          <div className="flex items-center gap-[8px]">
            <input
              type="checkbox"
              id="resultCurrentUseApi"
              className="w-[24px] h-[24px] accent-tech-cyan-400 border-2 border-tech-cyan-400 rounded-lg tech-glow"
              checked={currentUseApi}
              onChange={e => setCurrentUseApi(e.target.checked)}
              disabled={isAnimating}
              style={{ verticalAlign: "middle" }}
            />
            <label htmlFor="resultCurrentUseApi" className="text-sm text-tech-cyan-400 hover:text-tech-cyan-300 transition-colors cursor-pointer">API</label>
          </div>
        </form>
      </div>
    </div>
  );
}
