import os
from app.chat_core.openai_client import openai_client


def normalize_metrics_with_llm(question: str, model: str = "gpt-4o") -> str:
    """
    normalize metrics with openai llm
    model: OpenAI model name
    """
    # check if contains possible sensor metrics keywords
    metric_keywords = ['co2', 'humidity', 'temp', 'temperature', 'occupancy']
    has_metrics = any(keyword in question.lower()
                      for keyword in metric_keywords)

    # if no metrics keywords, return original question
    if not has_metrics:
        return question

    prompt = f"Only standardize sensor metric names to: CO2, Humidity, Temp1, Temp2, Occupancy. If no sensor metrics mentioned, return the original question unchanged.\n\nOriginal: {question}"
    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=200,
    )
    return response.choices[0].message.content.strip()
