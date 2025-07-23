import os
from openai import OpenAI


def normalize_metrics_with_llm(question: str, model: str = "gpt-3.5-turbo") -> str:
    """
    用OpenAI LLM标准化指标名
    model: 指定OpenAI模型名
    """
    # 快速检查是否包含可能的传感器指标关键词
    metric_keywords = ['co2', 'humidity', 'temp', 'temperature', 'occupancy', '二氧化碳', '湿度', '温度', '占用']
    has_metrics = any(keyword in question.lower() for keyword in metric_keywords)
    
    # 如果没有传感器相关关键词，直接返回原问题
    if not has_metrics:
        return question
    
    import os
    from openai import OpenAI
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = f"Only standardize sensor metric names to: CO2, Humidity, Temp1, Temp2, Occupancy. If no sensor metrics mentioned, return the original question unchanged.\n\nOriginal: {question}"
    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=200,
    )
    return response.choices[0].message.content.strip()
