# 本文件对应需求：
# 2.1 意图分类，识别问题类型（查询？分析？预测？）
# - 关键词/llm/模型分类器等方法
import os
from openai import OpenAI


def classify_intent(question: str) -> str:
    """
    用OpenAI LLM判断用户问题的意图类型，只返回 'sql'、'predict'、'chat' 三类之一。
    """
    import datetime
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prompt = f"""
Classify the user's intent for an IAQ (Indoor Air Quality) system. Return only one word:

- sql: Asking for CURRENT or HISTORICAL data values/statistics/analysis
  Examples: "What is the CO2 level?", "Show me humidity data", "Average temperature last week"
  
- predict: Asking for FUTURE predictions, trends, or forecasts
  Examples: "Predict tomorrow's CO2", "Will temperature increase?", "Future trend analysis"
  
- chat: General conversation, explanations, or non-data questions
  Examples: "What is IAQ?", "How does CO2 affect health?", "Hello"

Key distinction: If asking for existing data values (current/past), use 'sql'. Only use 'predict' for explicit future/forecasting requests.

Current time: {now}

Question: {question}

Return only: sql, predict, or chat
"""
    response = openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10,
        temperature=0
    )
    intent = response.choices[0].message.content.strip().lower()
    # 保险起见，做个校验
    if intent not in ["sql", "predict", "chat"]:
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
