# classify intent (analysis, prediction, visualization, chat)

import os
from openai import OpenAI

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def classify_intent(question: str, model: str = "gpt-4o") -> str:
    """
    classify intent based on semantic understanding
    only analyze the question itself, not depend on conversation_history
    """
    q = question.lower().strip()

    # keywords stop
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

    # llm classify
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
