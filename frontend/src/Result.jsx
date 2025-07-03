import { useUser } from "./UserContext";

export default function Result({ 
  question, 
  useApi, 
  onAskAnother, 
  isAnimating = false 
}) {
  const { isDarkMode } = useUser();

  return (
    <div 
      className="bg-white dark:bg-gray-800 p-[40px] shadow-md w-[600px] max-w-[95vw] text-center border border-gray-300 dark:border-gray-600"
      style={{ 
        fontFamily: "'Comic Sans MS', cursive",
        borderRadius: '12px',
        // 添加 Result 动画效果
        transform: isAnimating ? 'translateY(-100px) scale(0.95)' : 'translateY(0) scale(1)',
        opacity: isAnimating ? 0.4 : 1,
        filter: isAnimating ? 'blur(1px)' : 'blur(0px)',
        transition: 'all 1000ms cubic-bezier(0.25, 0.46, 0.45, 0.94)'
      }}
    >
      <h2 
        className="text-3xl mb-[20px] font-bold text-black dark:text-gray-100"
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        Result
      </h2>
      <div 
        className="mb-[12px] text-lg text-gray-700 dark:text-gray-300"
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        Your question:
      </div>
      <div 
        className="mb-[24px] text-xl font-semibold text-black dark:text-gray-100"
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        {question}
      </div>
      <div 
        className="mb-[8px] text-gray-700 dark:text-gray-300"
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        Using API Data: {useApi ? "Yes" : "No"}
      </div>
      <div 
        className="mb-[24px] text-gray-500 dark:text-gray-400"
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        (AI answer or API results will be displayed here)
      </div>
      <button
        className="px-[28px] py-[8px] bg-[#aab4f8] dark:bg-blue-600 rounded-xl border border-black dark:border-gray-400 font-bold hover:bg-[#90a3f8] dark:hover:bg-blue-500 transition text-black dark:text-gray-100"
        onClick={onAskAnother}
        disabled={isAnimating}
        style={{
          opacity: isAnimating ? 0 : 1,
          transition: 'opacity 400ms ease-out'
        }}
      >
        Ask another question
      </button>
    </div>
  );
}
