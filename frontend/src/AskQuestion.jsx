import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import Sidebar from "./Sidebar";
import { useUser } from "./UserContext";
import Result from "./Result";
import { askQuestionAPI } from "./api";
import Copyright from "./Copyright";

export default function AskQuestion() {
  const [question, setQuestion] = useState("");
  const [useApi, setUseApi] = useState(true);
  const [selectedModel, setSelectedModel] = useState("gpt-4o");
  const [isAnimating, setIsAnimating] = useState(false);
  const [showResult, setShowResult] = useState(false);

  const [conversations, setConversations] = useState([]);
  const [currentQuestion, setCurrentQuestion] = useState("");
  const [currentUseApi, setCurrentUseApi] = useState(true);
  const [currentSelectedModel, setCurrentSelectedModel] = useState("gpt-4o");
  const navigate = useNavigate();
  const { isDarkMode, fileId } = useUser();
  const conversationEndRef = useRef(null);

  const availableModels = [
    { value: "gpt-4o", label: "GPT-4o" },
    { value: "gpt-4o-mini", label: "GPT-4o-mini" },
    { value: "gpt-4.1", label: "GPT-4.1" },
    { value: "gpt-4.1-mini", label: "GPT-4.1 mini" },
  ];

  const scrollToBottom = () => {
    setTimeout(() => {
      conversationEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, 300);
  };

  useEffect(() => {
    if (conversations.length > 0) {
      scrollToBottom();
    }
  }, [conversations]);

  useEffect(() => {
    const textareas = document.querySelectorAll(".question-input");
    textareas.forEach((textarea) => {
      if (textarea) {
        textarea.style.height = "36px";
        textarea.style.overflowY = "hidden";
      }
    });
  }, [showResult]);

  const addNewConversation = async (question, useApi, model) => {
    // add new conversation to history, show loading status first
    const newConversation = {
      question,
      useApi,
      model,
      isLoading: true,
      answer: "",
      error: "",
    };

    setConversations((prev) => [...prev, newConversation]);

    try {
      let answer = "";

      let option = null;

      if (fileId && useApi) {
        console.log(
          "Calling API with question:",
          question,
          "fileId:",
          fileId,
          "model:",
          model
        );
        const response = await askQuestionAPI(question, fileId, model);
        answer = response.answer;
        option = response.option;
        console.log("Received response:", {
          answer: answer.substring(0, 100) + "...",
          option,
        });
      } else {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        answer =
          "Not connected to AI. Please upload a data file and check 'Using AI' option to get real AI responses.";
      }

      setConversations((prev) =>
        prev.map((conv, index) =>
          index === prev.length - 1
            ? { ...conv, isLoading: false, answer, option }
            : conv
        )
      );
    } catch (error) {
      console.error("API call failed:", error);

      setConversations((prev) =>
        prev.map((conv, index) =>
          index === prev.length - 1
            ? {
                ...conv,
                isLoading: false,
                error: error.message,
                answer:
                  "Sorry, an error occurred while getting the answer. Please check your network connection or try again later.",
              }
            : conv
        )
      );
    }
  };

  const handleSubmit = (e) => {
    console.log("handleSubmit called!", e);
    e?.preventDefault();
    if (!question.trim()) {
      console.log("No question entered");
      return;
    }
    if (isAnimating) {
      console.log("Animation in progress");
      return;
    }

    console.log("Processing question:", question);

    const submittedQuestion = question;
    const submittedUseApi = useApi;
    const submittedModel = selectedModel;

    setQuestion("");
    setUseApi(true);
    setSelectedModel("gpt-4o");

    setIsAnimating(true);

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

    setCurrentQuestion("");
    setCurrentUseApi(true);
    setCurrentSelectedModel("gpt-4o");

    addNewConversation(question, useApi, model);
  };

  const handleStartNewConversation = () => {
    setShowResult(false);
    setConversations([]);
    setQuestion("");
    setUseApi(true);
    setSelectedModel("gpt-4o");
    setCurrentQuestion("");
    setCurrentUseApi(true);
    setCurrentSelectedModel("gpt-4o");
    setIsAnimating(false);

    const textareas = document.querySelectorAll(".question-input");
    textareas.forEach((textarea) => {
      textarea.style.height = "2.75rem";
      textarea.style.overflowY = "hidden";
    });
  };

  const resetTextareas = () => {
    const textareas = document.querySelectorAll(".question-input");
    textareas.forEach((textarea) => {
      textarea.style.height = "2.75rem";
      textarea.style.overflowY = "hidden";
    });
  };

  const handleEmergencyReset = () => {
    handleStartNewConversation();
    resetTextareas();
  };

  return (
    <div className="flex h-screen w-full relative app-background overflow-hidden">
      <div className="absolute inset-0 tech-bg-blur"></div>

      <Sidebar />
      <div className="flex-1 flex flex-col relative z-10">
        <div className="w-full text-center py-[20px] border-b border-tech-cyan-400/30 shadow-lg relative tech-glass-card flex-shrink-0">
          <span
            className="tech-title font-bold tracking-widest text-[22px] tech-float"
            style={{
              fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
              letterSpacing: "0.12em",
            }}
          >
            Building Sensor Data Analysis System
          </span>
        </div>

        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-y-auto overflow-x-hidden">
            <div className="flex flex-col items-center justify-center relative min-h-full overflow-hidden">
              {/* Ask Question content */}
              <div
                className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-500 ease-out ${
                  showResult ? "opacity-0 pointer-events-none" : "opacity-100"
                }`}
                style={{
                  transform: showResult ? "scale(0.95)" : "scale(1)",
                  opacity: showResult ? 0 : 1,
                  position: "absolute",
                  left: 0,
                  right: 0,
                  top: 0,
                  bottom: 0,
                }}
              >
                <div
                  className="text-center light-text-backdrop transition-all duration-500 ease-in-out"
                  style={{
                    transform: isAnimating
                      ? "translateY(-150px)"
                      : "translateY(0)",
                    opacity: isAnimating ? 0.3 : 1,
                    transition:
                      "all 1000ms cubic-bezier(0.25, 0.46, 0.45, 0.94)",
                    width: "90%",
                    maxWidth:
                      question.length > 40
                        ? Math.min(600 + (question.length - 40) * 6, 1000) +
                          "px"
                        : "600px",
                    margin: "0 auto",
                  }}
                >
                  <h2
                    className="text-4xl font-normal mb-[12px] text-tech-cyan-400 tech-title tech-float"
                    style={{
                      fontFamily:
                        "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      opacity: isAnimating ? 0 : 1,
                      transition: "opacity 400ms ease-out",
                    }}
                  >
                    Ask&nbsp; me&nbsp; a&nbsp; Question
                  </h2>
                  <div
                    className="text-tech-cyan-300/80 mb-[8px] text-lg"
                    style={{
                      fontFamily:
                        "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      opacity: isAnimating ? 0 : 1,
                      transition: "opacity 400ms ease-out",
                      textShadow: isDarkMode
                        ? "0 2px 4px rgba(0, 0, 0, 0.4)"
                        : "0 1px 3px rgba(0, 0, 0, 0.2)",
                    }}
                  >
                    Example:
                  </div>
                  <div
                    className="text-white/70 mb-[28px]"
                    style={{
                      fontFamily:
                        "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      opacity: isAnimating ? 0 : 1,
                      transition: "opacity 400ms ease-out",
                    }}
                  >
                    "What is the occupancy trend for the past 3 months?"
                    <br />
                    "Will CO2 levels exceed safe limits next week?"
                  </div>

                  {/* question input box */}
                  <form
                    onSubmit={handleSubmit}
                    className="w-full mx-auto mb-[32px] transition-all duration-500 ease-in-out"
                    style={{
                      width: "100%",
                      maxWidth:
                        question.length > 40
                          ? Math.min(500 + (question.length - 40) * 5, 800) +
                            "px"
                          : "500px",
                    }}
                  >
                    <div
                      className={`relative flex items-center w-full tech-glass-card tech-border rounded-3xl p-1 question-input-container ${
                        isAnimating ? "animating" : ""
                      }`}
                    >
                      <textarea
                        className="question-input"
                        placeholder="Type your question here"
                        value={question}
                        onChange={(e) => {
                          setQuestion(e.target.value);

                          // Auto-resize only when necessary
                          const textarea = e.target;
                          const maxHeight = 120;

                          // Auto-resize with smooth animation
                          const adjustHeight = () => {
                            // Save current height
                            const currentHeight = textarea.style.height;

                            // Reset to 0 to get accurate scrollHeight
                            textarea.style.height = "0px";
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
                              textarea.style.height = newHeight + "px";
                              // Handle scrollbar
                              textarea.style.overflowY =
                                newHeight >= maxHeight ? "auto" : "hidden";
                            }, 0);
                          };

                          requestAnimationFrame(adjustHeight);
                        }}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && !e.shiftKey) {
                            e.preventDefault();
                            handleSubmit(e);
                          }
                        }}
                        disabled={isAnimating}
                        rows={1}
                      />
                      <button
                        type="submit"
                        className={`question-send-button ${
                          question.trim() && !isAnimating ? "active-glow" : ""
                        }`}
                        disabled={isAnimating || !question.trim()}
                      >
                        <svg
                          className="w-full h-full"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          viewBox="0 0 24 24"
                        >
                          <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" />
                        </svg>
                      </button>
                    </div>
                  </form>

                  {/* checkbox and model selection */}
                  <div
                    className="flex flex-col items-center justify-center gap-[12px] mt-[8px]"
                    style={{
                      fontFamily:
                        "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      opacity: isAnimating ? 0 : 1,
                      transition: "opacity 400ms ease-out",
                    }}
                  >
                    <div className="flex items-center gap-[12px]">
                      <input
                        type="checkbox"
                        id="useapi"
                        className="w-[24px] h-[24px] accent-tech-cyan-400 border-2 border-tech-cyan-400 rounded-lg tech-glow"
                        checked={useApi}
                        onChange={(e) => setUseApi(e.target.checked)}
                        disabled={isAnimating}
                        style={{ verticalAlign: "middle" }}
                      />
                      <label
                        htmlFor="useapi"
                        className="text-xl text-white/90 hover:text-tech-cyan-400 transition-colors cursor-pointer"
                      >
                        Using AI
                      </label>
                    </div>

                    {/* model selection dropdown */}
                    <div className="flex items-center gap-[12px]">
                      <label
                        htmlFor="model-select"
                        className="text-lg text-white/90 hover:text-tech-cyan-400 transition-colors"
                      >
                        Model:
                      </label>
                      <select
                        id="model-select"
                        className="px-[12px] py-[6px] bg-slate-800/80 border border-tech-cyan-400/50 rounded-lg text-tech-cyan-400 tech-glow focus:outline-none focus:ring-2 focus:ring-tech-cyan-400 backdrop-blur-sm"
                        value={selectedModel}
                        onChange={(e) => setSelectedModel(e.target.value)}
                        disabled={isAnimating}
                        style={{
                          fontFamily:
                            "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                        }}
                      >
                        {availableModels.map((model) => (
                          <option
                            key={model.value}
                            value={model.value}
                            className="bg-slate-800 text-tech-cyan-400"
                          >
                            {model.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Reset button */}
                  <div
                    className="flex justify-center mt-[16px]"
                    style={{
                      opacity: isAnimating ? 0 : 1,
                      transition: "opacity 400ms ease-out",
                    }}
                  >
                    <button
                      onClick={handleEmergencyReset}
                      className="px-4 py-2 tech-glass-card hover:bg-tech-cyan-400/20 text-tech-cyan-400 hover:text-tech-cyan-300 text-sm rounded-xl transition-all duration-300 tech-glow border border-tech-cyan-400/30"
                      title="Reset if interface gets stuck"
                      style={{
                        fontFamily:
                          "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
                      }}
                    >
                      Reset Interface
                    </button>
                  </div>
                </div>
              </div>

              {/* Result content - using imported Result component */}
              <div
                className={`absolute inset-0 flex flex-col items-center justify-center transition-all duration-500 ease-out ${
                  showResult ? "opacity-100" : "opacity-0 pointer-events-none"
                }`}
                style={{
                  transform: showResult ? "scale(1)" : "scale(0.95)",
                  opacity: showResult ? 1 : 0,
                  position: "absolute",
                  left: 0,
                  right: 0,
                  top: 0,
                  bottom: 0,
                }}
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

              {/* loading animation overlay */}
              {isAnimating && (
                <div className="absolute inset-0 z-50 flex items-center justify-center animate-fade-in">
                  <div
                    className="text-2xl font-semibold animate-pulse animate-scale-in"
                    style={{
                      background: isDarkMode
                        ? "rgba(10, 20, 30, 0.95)"
                        : "rgba(255, 255, 255, 0.95)",
                      border: "2px solid #06b6d4",
                      borderRadius: "24px",
                      padding: "32px 48px",
                      boxShadow: "0 8px 32px rgba(6, 182, 212, 0.4)",
                      color: "#06b6d4",
                      fontWeight: "600",
                    }}
                  >
                    Processing your question...
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
      <Copyright />
    </div>
  );
}
