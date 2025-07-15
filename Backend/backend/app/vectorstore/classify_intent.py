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
You are an intent classifier. Based on the user's question, determine its intent and return only one of the following three types:
- sql: if the question requires querying the database or involves data analysis (including analysis of historical or current data)
- predict: if the question requires forecasting or trend prediction about the future
- chat: if it is just a general conversation or consultation

Current system time: {now}
Note: If the question is about analyzing or summarizing existing or past data, classify it as 'sql'. Only classify as 'predict' if the user is asking about future trends or making a forecast.

User question: {question}
Please return only the intent type, and nothing else.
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
