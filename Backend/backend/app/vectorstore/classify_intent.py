# 本文件对应需求：
# 2.1 意图分类，识别问题类型（查询？分析？预测？）
# - 关键词/llm/模型分类器等方法
import os
from openai import OpenAI


def classify_intent(question: str) -> str:
    """
    用OpenAI LLM判断用户问题的意图类型，只返回 'sql'、'predict'、'chat' 三类之一。
    """
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = f"""
你是一个意图分类器。请根据用户的问题，判断其意图类型，只返回以下三类之一：
- sql：如果问题需要查数据库或涉及数据分析（如"查询"、"多少"、"数据"等）
- predict：如果问题需要做预测或趋势分析（如"预测"、"趋势"、"未来"等）
- chat：如果是问候、咨询、知识问答或普通对话（如"你好"、"什么是"、"hi"等）

用户问题：{question}
请只返回intent类型，不要多余内容。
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
