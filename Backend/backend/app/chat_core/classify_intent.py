# 本文件对应需求：
# 2.1 意图分类，识别问题类型（查询？分析？预测？）
# - 关键词/llm/模型分类器等方法
import os
from openai import OpenAI


def classify_intent(question: str, conversation_history: list = None, model: str = "gpt-4o") -> str:
    """
    智能意图分类：基于语义理解和上下文分析
    """
    # 快速预处理：直接识别明显的聊天类型
    simple_greetings = ['hi', 'hello', 'hey', 'thanks', 'thank you', 'goodbye', 'bye', 'ok', 'okay']
    if question.lower().strip() in simple_greetings:
        return "chat"
    
    # 新增：可视化关键词优先判断
    visualize_keywords = ["chart", "visualize", "plot", "bar chart", "line chart", "pie chart", "graph", "diagram"]
    if any(k in question.lower() for k in visualize_keywords):
        return "visualize"
    
    # 使用智能上下文分析器
    from app.chat_core.context_analyzer import analyze_context_relevance
    
    try:
        context_analysis = analyze_context_relevance(question, conversation_history or [], model)
        
        # 如果上下文分析给出了明确建议，优先采用
        if context_analysis["is_contextual"] and context_analysis["related_to_previous"]:
            suggested_intent = context_analysis["suggested_intent"]
            if suggested_intent in ["sql", "predict", "chat", "visualize"]:
                return suggested_intent
                
    except Exception as e:
        print(f"Context analysis failed, falling back to standard classification: {e}")
    
    # 标准的意图分类
    import datetime
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    # 构建更智能的prompt
    context_info = ""
    if conversation_history:
        recent_conv = conversation_history[-1] if conversation_history else {}
        context_info = f"""
Previous conversation context:
- Previous question: \"{recent_conv.get('question', '')}\"  
- Previous intent: {recent_conv.get('intent', 'unknown')}
- Had data results: {bool(recent_conv.get('sql_result'))}
"""

    prompt = f"""
Classify user intent for IAQ system. Be precise about data vs knowledge requests.

Current question: \"{question}\"
{context_info}

Classification rules:
- sql: ONLY specific data queries with measurable conditions
  Examples: "highest CO2 value", "average temperature in room A101", "humidity data last week"
  Must involve: specific rooms, time periods, numerical values, comparisons
  
- predict: Future forecasts with explicit time indicators
  Examples: "predict next week", "forecast tomorrow", "what will happen"
  Must have: future time references
  
- visualize: User requests for data visualization, charts, plots, or graphical representation
  Examples: "visualize the CO2 trend", "draw a bar chart of humidity", "show a pie chart of occupancy"
  Must have: words like 'visualize', 'chart', 'plot', '图表', '可视化', '画图', etc.
  
- chat: Conceptual questions, explanations, general knowledge, how-to questions
  Examples: "How does humidity affect air quality?", "What is IAQ?", "Why is CO2 important?"
  Includes: explanations, definitions, general advice, educational content

Contextual rule:
- If the current question is a follow-up, clarification, or comparison to the previous question, please consider the previous question and intent together to determine the most accurate intent.
- If the current question is a new, independent question, classify based only on the current question.

CRITICAL: Questions asking "how", "why", "what is", "what does X affect" = chat (knowledge)
Questions asking for specific measurements, room data, statistics = sql (data)
Questions asking for visualization, chart, plot, 图表, 可视化 = visualize

Return only: sql, predict, visualize, or chat
"""
    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10,
        temperature=0
    )
    intent = response.choices[0].message.content.strip().lower()
    # 保险起见，做个校验
    if intent not in ["sql", "predict", "chat", "visualize"]:
        intent = "chat"
    return intent


# 示例用法
if __name__ == "__main__":
    test_questions = [
        "A101最近一周的CO2均值是多少？",
        "请预测下周A102的温度变化趋势。",
        "什么是IAQ？"
    ]
    for q in test_questions:
        print(f"问题: {q}")
        print(f"意图: {classify_intent(q)}")
        print("-" * 30)
