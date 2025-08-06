# 本文件对应需求：
# 2.1 意图分类，识别问题类型（查询？分析？预测？）
# - 关键词/llm/模型分类器等方法
import os
from openai import OpenAI

# 模块级只实例化一次
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def classify_intent(question: str, model: str = "gpt-4o") -> str:
    """
    智能意图分类：基于语义理解
    只分析增强后的问题本身，不再依赖 conversation_history
    """
    q = question.lower().strip()

    # --- 关键词早停（全英文） ---
    greet = {'hi', 'hello', 'hey', 'thanks',
             'thank you', 'goodbye', 'bye', 'ok', 'okay'}
    if q in greet:
        return "chat"

    viz_kw = [
        "chart", "visualize", "plot", "graph", "diagram",
        "line chart", "bar chart", "pie chart", "scatter plot", "histogram", "map", "trend graph", "draw a chart", "show a chart"
    ]
    if any(k in q for k in viz_kw):
        return "visualize"

    future_kw = [
        "tomorrow", "next", "forecast", "predict", "future", "expected", "estimate", "projection", "will ", "in the future", "trend for"
    ]
    if any(k in q for k in future_kw):
        return "predict"

    # --- LLM 分类 ---
    system_prompt = (
        "You are an IAQ intent classifier.\n"
        "Return ONLY one of: sql, predict, visualize, chat.\n"
        "Rules:\n"
        "- sql: asks for specific historical data/metrics.\n"
        "- predict: asks about future values (forecast).\n"
        "- visualize: requests charts/plots.\n"
        "- chat: conceptual or explanatory questions."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": question}
    ]

    resp = openai_client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=5,
        temperature=0
    )
    intent = resp.choices[0].message.content.strip().lower()
    return intent if intent in {"sql", "predict", "visualize", "chat"} else "chat"


# 示例用法
if __name__ == "__main__":
    test_questions = [
        "What is the average CO2 in A101 last week?",
        "Predict the temperature trend for A102 next week.",
        "What is IAQ?",
        "Draw a line chart of CO2 in K-C27-101"
    ]
    for q in test_questions:
        print(f"问题: {q}")
        print(f"意图: {classify_intent(q)}")
        print("-" * 30)
