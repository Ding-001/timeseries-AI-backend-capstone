import { useUser } from "./UserContext";
import { useEffect, useRef, useState } from "react";
import ReactECharts from "echarts-for-react";

export default function Result({
  conversations = [],
  onStartNewConversation,
  isAnimating = false,
  currentQuestion,
  setCurrentQuestion,
  currentUseApi,
  setCurrentUseApi,
  currentSelectedModel,
  setCurrentSelectedModel,
  availableModels,
  onContinueConversation: handleContinueConversation,
}) {
  const { isDarkMode } = useUser();
  const chatContainerRef = useRef(null);
  const [containerHeight, setContainerHeight] = useState(400);

  const parseChartOption = (option) => {
    if (!option) return null;

    try {
      const parsed = typeof option === "string" ? JSON.parse(option) : option;

      // Apply dark mode styling if enabled
      if (isDarkMode && parsed) {
        // Apply dark mode colors to title
        if (parsed.title) {
          parsed.title.textStyle = {
            ...parsed.title.textStyle,
            color: "#ffffff",
          };
          if (parsed.title.subtextStyle) {
            parsed.title.subtextStyle = {
              ...parsed.title.subtextStyle,
              color: "#cccccc",
            };
          }
        }

        // Apply dark mode colors to legend
        if (parsed.legend) {
          parsed.legend.textStyle = {
            ...parsed.legend.textStyle,
            color: "#ffffff",
          };
        }

        // Apply dark mode colors to xAxis
        if (parsed.xAxis) {
          const xAxes = Array.isArray(parsed.xAxis)
            ? parsed.xAxis
            : [parsed.xAxis];
          xAxes.forEach((axis) => {
            if (axis) {
              axis.axisLabel = {
                ...axis.axisLabel,
                color: "#cccccc",
              };
              axis.axisLine = {
                ...axis.axisLine,
                lineStyle: {
                  ...axis.axisLine?.lineStyle,
                  color: "#666666",
                },
              };
              axis.splitLine = {
                ...axis.splitLine,
                lineStyle: {
                  ...axis.splitLine?.lineStyle,
                  color: "#333333",
                },
              };
              if (axis.name) {
                axis.nameTextStyle = {
                  ...axis.nameTextStyle,
                  color: "#ffffff",
                };
              }
            }
          });
        }

        // Apply dark mode colors to yAxis
        if (parsed.yAxis) {
          const yAxes = Array.isArray(parsed.yAxis)
            ? parsed.yAxis
            : [parsed.yAxis];
          yAxes.forEach((axis) => {
            if (axis) {
              axis.axisLabel = {
                ...axis.axisLabel,
                color: "#cccccc",
              };
              axis.axisLine = {
                ...axis.axisLine,
                lineStyle: {
                  ...axis.axisLine?.lineStyle,
                  color: "#666666",
                },
              };
              axis.splitLine = {
                ...axis.splitLine,
                lineStyle: {
                  ...axis.splitLine?.lineStyle,
                  color: "#333333",
                },
              };
              if (axis.name) {
                axis.nameTextStyle = {
                  ...axis.nameTextStyle,
                  color: "#ffffff",
                };
              }
            }
          });
        }

        // Apply dark mode colors to tooltip
        if (parsed.tooltip) {
          parsed.tooltip.backgroundColor = "rgba(50, 50, 50, 0.9)";
          parsed.tooltip.borderColor = "#666666";
          parsed.tooltip.textStyle = {
            ...parsed.tooltip.textStyle,
            color: "#ffffff",
          };
        }

        // Apply dark mode colors to grid background
        if (parsed.grid) {
          parsed.grid.backgroundColor = "transparent";
        }
      }

      return parsed;
    } catch (error) {
      console.error("Failed to parse chart option:", error);
      return null;
    }
  };

  useEffect(() => {
    return () => {
      const containers = document.querySelectorAll("[data-echarts-container]");
      containers.forEach((container) => {
        if (container._resizeObserver) {
          container._resizeObserver.disconnect();
          clearTimeout(container._resizeTimer);
        }
      });
    };
  }, []);

  useEffect(() => {
    if (chatContainerRef.current) {
      const scrollToBottom = () => {
        chatContainerRef.current.scrollTop =
          chatContainerRef.current.scrollHeight;
      };

      // delay scroll to bottom, ensure DOM is updated
      const timer = setTimeout(scrollToBottom, 100);
      return () => clearTimeout(timer);
    }
  }, [conversations]); // when conversations change, trigger scroll

  // when new question is loaded, also scroll
  useEffect(() => {
    if (conversations.length > 0 && chatContainerRef.current) {
      const lastConversation = conversations[conversations.length - 1];
      if (lastConversation.isLoading) {
        const scrollToBottom = () => {
          chatContainerRef.current.scrollTop =
            chatContainerRef.current.scrollHeight;
        };
        const timer = setTimeout(scrollToBottom, 50);
        return () => clearTimeout(timer);
      }
    }
  }, [conversations]);

  // Calculate dynamic width based on longest message
  const [containerWidth, setContainerWidth] = useState(600);
  const [previousConversations, setPreviousConversations] = useState([]);

  useEffect(() => {
    // calculate max message length
    let maxLength = 0;
    let hasNewAnswer = false;

    conversations.forEach((conv, index) => {
      const questionLength = conv.question?.length || 0;
      const answerLength = conv.answer?.length || 0;
      maxLength = Math.max(maxLength, questionLength, answerLength);

      // check if there is a new answer (from loading to having answer)
      if (
        previousConversations[index]?.isLoading &&
        !conv.isLoading &&
        conv.answer
      ) {
        hasNewAnswer = true;
      }
    });

    // calculate target width
    const baseWidth = conversations.length === 0 ? 600 : 900;
    const targetWidth =
      maxLength > 100
        ? Math.min(baseWidth + (maxLength - 100) * 3, 1400)
        : baseWidth;

    // if there is a new answer, use requestAnimationFrame to ensure animation
    if (hasNewAnswer) {
      // first set a middle width
      setContainerWidth((prev) => Math.min(prev, targetWidth - 50));
      // then set target width in the next frame
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          setContainerWidth(targetWidth);
        });
      });
    } else {
      // normal case, just set
      setContainerWidth(targetWidth);
    }

    // update previous conversation state
    setPreviousConversations([...conversations]);
  }, [conversations]);

  // calculate container height
  useEffect(() => {
    const calculateHeight = () => {
      const baseHeight = 400;
      const headerHeight = 80; // title area height
      const inputAreaHeight = 120; // bottom input area height
      const perConversationHeight = 500; // Significantly increase estimated height per conversation, considering long text and images
      const padding = 60; // content area padding

      const contentHeight =
        baseHeight + conversations.length * perConversationHeight;
      const maxHeight = window.innerHeight - 150; // reduce distance to top and bottom
      const newHeight = Math.min(contentHeight, maxHeight);
      setContainerHeight(newHeight);
    };

    calculateHeight();
    // listen to window size change
    window.addEventListener("resize", calculateHeight);
    return () => window.removeEventListener("resize", calculateHeight);
  }, [conversations.length]);

  return (
    <div
      className={`result-backdrop w-full shadow-md rounded-tech ${
        isAnimating ? "animating" : ""
      }`}
      style={{
        maxWidth: `${containerWidth}px`,
        height: `${containerHeight}px`,
        minHeight: "400px",
        maxHeight: "calc(100vh - 150px)",
        transition: "all 0.5s cubic-bezier(0.4, 0, 0.2, 1)",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      {/* title area */}
      <div
        style={{
          paddingTop: "14px",
          paddingBottom: "10px",
          paddingLeft: "20px",
          paddingRight: "20px",
          flexShrink: 0,
        }}
      >
        <h2
          className="text-2xl font-bold text-tech-cyan-400 tech-title text-center"
          style={{ margin: 0 }}
        >
          AI Conversation
        </h2>
      </div>

      {/* conversation history area */}
      <div
        ref={chatContainerRef}
        className="flex-1 overflow-y-auto space-y-[16px] chat-container"
        style={{
          minHeight: "150px",
          paddingLeft: "20px",
          paddingRight: "20px",
          paddingTop: "12px",
          paddingBottom: "12px",
        }}
      >
        {conversations.length === 0 ? (
          <div className="text-center text-tech-cyan-400/70 py-[40px]">
            Start a conversation by asking a question!
          </div>
        ) : (
          conversations.map((conv, index) => (
            <div
              key={index}
              className="space-y-[12px] animate-fade-in-up"
              style={{
                animationDelay: `${index * 50}ms`,
              }}
            >
              {/* user question */}
              <div className="flex justify-end">
                <div className="max-w-[85%] result-message-user text-white p-[12px] rounded-lg message-bubble-right transition-all duration-500">
                  <div className="text-sm">{conv.question}</div>
                  {conv.useApi && (
                    <div className="text-xs opacity-75 mt-[4px]">Using AI</div>
                  )}
                </div>
              </div>

              {/* AI answer */}
              <div className="flex justify-start">
                <div className="relative">
                  {/* loading state chat box */}
                  <div
                    className="result-message-ai p-[12px] rounded-lg message-bubble-left"
                    style={{
                      position: conv.isLoading ? "relative" : "absolute",
                      opacity: conv.isLoading ? 1 : 0,
                      width: "auto",
                      transition: "opacity 0.3s ease-in-out",
                      visibility: conv.isLoading ? "visible" : "hidden",
                    }}
                  >
                    <div className="text-sm text-tech-cyan-400">
                      <span className="inline-flex items-baseline gap-1 whitespace-nowrap">
                        <span className="inline-block w-1.5 h-1.5 bg-tech-cyan-400 rounded-full animate-bounce align-middle"></span>
                        <span className="inline-block w-1.5 h-1.5 bg-tech-cyan-400 rounded-full animate-bounce animation-delay-100 align-middle"></span>
                        <span className="inline-block w-1.5 h-1.5 bg-tech-cyan-400 rounded-full animate-bounce animation-delay-200 align-middle"></span>
                        <span className="ml-2 animate-pulse">
                          AI is thinking...
                        </span>
                      </span>
                    </div>
                  </div>

                  {/* actual content chat box */}
                  {!conv.isLoading && (
                    <div
                      className="result-message-ai p-[12px] rounded-lg message-bubble-left animate-expand-width"
                      style={{
                        maxWidth: "85%",
                        width: "fit-content",
                      }}
                    >
                      {conv.error ? (
                        <div className="text-red-400 text-sm animate-fade-in">
                          <strong>Error:</strong> {conv.error}
                        </div>
                      ) : (
                        <div className="text-tech-cyan-400 text-sm animate-fade-in">
                          <div className="whitespace-pre-wrap">
                            {conv.answer}
                          </div>
                          {(() => {
                            console.log("conv.option raw:", conv.option);

                            const parsedOption = parseChartOption(conv.option);
                            console.log("parsedOption:", parsedOption);

                            if (!conv.option) return null;

                            if (parsedOption === null) {
                              return (
                                <div className="mt-4 text-red-400 text-xs">
                                  Chart data format error
                                </div>
                              );
                            }

                            return (
                              <div className="mt-4">
                                <ReactECharts
                                  option={parsedOption}
                                  style={{ height: 400, width: "100%" }}
                                  notMerge={true}
                                  lazyUpdate={true}
                                  opts={{ renderer: "canvas" }}
                                  onChartReady={(echartsInstance) => {
                                    // get chart container element
                                    const chartContainer =
                                      echartsInstance.getDom();

                                    // add identifier for cleanup
                                    chartContainer.setAttribute(
                                      "data-echarts-container",
                                      "true"
                                    );

                                    // create ResizeObserver to listen to container size change
                                    const resizeObserver = new ResizeObserver(
                                      () => {
                                        // debounce to avoid frequent calls
                                        clearTimeout(
                                          chartContainer._resizeTimer
                                        );
                                        chartContainer._resizeTimer =
                                          setTimeout(() => {
                                            if (
                                              echartsInstance &&
                                              !echartsInstance.isDisposed()
                                            ) {
                                              echartsInstance.resize();
                                            }
                                          }, 100);
                                      }
                                    );

                                    // start listening to container
                                    resizeObserver.observe(chartContainer);

                                    // store observer on container for cleanup
                                    chartContainer._resizeObserver =
                                      resizeObserver;

                                    // immediately execute resize to solve initial rendering problem
                                    setTimeout(() => {
                                      if (
                                        echartsInstance &&
                                        !echartsInstance.isDisposed()
                                      ) {
                                        echartsInstance.resize();
                                      }
                                    }, 0);
                                  }}
                                />
                              </div>
                            );
                          })()}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* bottom input box area */}
      <div className="p-[20px] flex-shrink-0">
        <form
          onSubmit={handleContinueConversation}
          className="flex w-full items-center justify-center gap-6"
        >
          {/* Start New Conversation button - smaller design */}
          <button
            type="button"
            className="tech-button px-[16px] py-[8px] rounded-xl font-medium text-sm hover:scale-105 transition-all duration-300 tech-glow whitespace-nowrap"
            onClick={onStartNewConversation}
            disabled={isAnimating}
            style={{
              fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
              opacity: isAnimating ? 0.5 : 1,
              marginRight: "5px",
            }}
          >
            New Chat
          </button>

          <div
            className={`relative flex items-center w-full tech-glass-card tech-border rounded-3xl p-1 question-input-container transition-all duration-500 ease-in-out ${
              isAnimating ? "animating" : ""
            }`}
            style={{
              width: "100%",
              maxWidth:
                currentQuestion.length > 40
                  ? Math.min(500 + (currentQuestion.length - 40) * 5, 800) +
                    "px"
                  : "500px",
            }}
          >
            <textarea
              className="question-input"
              placeholder="Continue the conversation..."
              value={currentQuestion}
              onChange={(e) => {
                setCurrentQuestion(e.target.value);
                // Auto-resize textarea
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
                  handleContinueConversation(e);
                }
              }}
              disabled={isAnimating}
              rows={1}
            />
            <button
              type="submit"
              className={`question-send-button ${
                currentQuestion.trim() && !isAnimating ? "active-glow" : ""
              }`}
              disabled={isAnimating || !currentQuestion.trim()}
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
          <div className="flex items-center gap-[8px]">
            <input
              type="checkbox"
              id="resultCurrentUseApi"
              className="w-[24px] h-[24px] accent-tech-cyan-400 border-2 border-tech-cyan-400 rounded-lg tech-glow"
              checked={currentUseApi}
              onChange={(e) => setCurrentUseApi(e.target.checked)}
              disabled={isAnimating}
              style={{ verticalAlign: "middle" }}
            />
            <label
              htmlFor="resultCurrentUseApi"
              className="text-sm text-tech-cyan-400 hover:text-tech-cyan-300 transition-colors cursor-pointer"
            >
              AI
            </label>

            {/* model selection dropdown */}
            <select
              className="px-[8px] py-[4px] bg-slate-800/80 border border-tech-cyan-400/50 rounded-lg text-tech-cyan-400 tech-glow focus:outline-none focus:ring-2 focus:ring-tech-cyan-400 backdrop-blur-sm text-sm"
              value={currentSelectedModel}
              onChange={(e) => setCurrentSelectedModel(e.target.value)}
              disabled={isAnimating}
              style={{
                fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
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
        </form>
      </div>
    </div>
  );
}
