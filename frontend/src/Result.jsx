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
      className="bg-white dark:bg-gray-800 w-full max-w-[800px] max-h-[600px] shadow-md border border-gray-300 dark:border-gray-600 flex flex-col"
      style={{ 
        fontFamily: "'Comic Sans MS', cursive",
        borderRadius: '12px',
        transform: isAnimating ? 'translateY(-50px) scale(0.98)' : 'translateY(0) scale(1)',
        opacity: isAnimating ? 0.6 : 1,
        transition: 'all 800ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
      }}
    >
      {/* 標題區域 */}
      <div className="p-[20px] border-b border-gray-200 dark:border-gray-600">
        <h2 className="text-2xl font-bold text-black dark:text-gray-100 text-center">
          AI Conversation
        </h2>
      </div>

      {/* 對話歷史區域 */}
      <div 
        ref={chatContainerRef}
        className="flex-1 p-[20px] overflow-y-auto space-y-[16px]"
        style={{ 
          maxHeight: '550px',
          scrollbarWidth: 'thin',
          scrollbarColor: isDarkMode ? '#4b5563 #374151' : '#d1d5db #f3f4f6',
          scrollBehavior: 'smooth' // 平滑滾動效果
        }}
      >
        {conversations.length === 0 ? (
          <div className="text-center text-gray-500 dark:text-gray-400 py-[40px]">
            Start a conversation by asking a question!
          </div>
        ) : (
          conversations.map((conv, index) => (
            <div key={index} className="space-y-[12px]">
              {/* 用戶問題 */}
              <div className="flex justify-end">
                <div 
                  className="max-w-[70%] bg-blue-500 text-white p-[12px] rounded-lg"
                  style={{ borderRadius: '18px 18px 4px 18px' }}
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
                  className="max-w-[70%] bg-gray-100 dark:bg-gray-700 text-black dark:text-gray-100 p-[12px] rounded-lg"
                  style={{ borderRadius: '18px 18px 18px 4px' }}
                >
                  {conv.isLoading ? (
                    <div className="flex items-center space-x-[8px]">
                      <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                      <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                      <span className="text-sm text-gray-500 dark:text-gray-400 ml-[8px]">AI is thinking...</span>
                    </div>
                  ) : conv.error ? (
                    <div className="text-red-600 dark:text-red-400 text-sm">
                      <strong>Error:</strong> {conv.error}
                    </div>
                  ) : (
                    <div 
                      className="text-sm whitespace-pre-wrap"
                      style={{ lineHeight: '1.5' }}
                    >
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
      <div className="p-[20px] border-t border-gray-200 dark:border-gray-600">
        <form 
          onSubmit={handleContinueConversation}
          className="flex w-full items-center gap-3"
        >
          <input
            type="text"
            className="flex-1 py-[10px] pl-[20px] pr-[16px] text-lg border border-black dark:border-gray-400 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 dark:focus:ring-blue-400 bg-white dark:bg-gray-800 text-black dark:text-gray-100"
            placeholder="Continue the conversation..."
            value={currentQuestion}
            onChange={e => setCurrentQuestion(e.target.value)}
            disabled={isAnimating}
            style={{ 
              fontFamily: "'Comic Sans MS', cursive",
              borderRadius: '16px 0 0 16px'
            }}
          />
          <button
            type="submit"
            className="flex items-center justify-center bg-[#90a3f8] dark:bg-gray-700 border border-black dark:border-gray-400 border-l-0 px-[16px] py-[10px] hover:bg-[#7a91f8] dark:hover:bg-gray-600 transition cursor-pointer active:scale-95"
            disabled={isAnimating || !currentQuestion.trim()}
            style={{ 
              borderRadius: '0 16px 16px 0',
              minHeight: '40px',
              opacity: (isAnimating || !currentQuestion.trim()) ? 0.5 : 1,
              transition: 'all 300ms ease'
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
              id="resultCurrentUseApi"
              className="w-[20px] h-[20px] accent-black dark:accent-blue-400 border-[6px] border-black dark:border-gray-400 rounded"
              checked={currentUseApi}
              onChange={e => setCurrentUseApi(e.target.checked)}
              disabled={isAnimating}
            />
            <label htmlFor="resultCurrentUseApi" className="text-sm text-black dark:text-gray-100">API</label>
          </div>
        </form>
      </div>
    </div>
  );
}
