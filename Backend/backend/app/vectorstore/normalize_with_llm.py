import os
from openai import OpenAI

# 在环境变量中设置OPENAI_API_KEY


def normalize_metrics_with_llm(question: str) -> str:
    prompt = f"""
Standardize these metric names only: CO2, Humidity, Temp, Occupancy
Keep all other words unchanged (especially floor numbers).
Fix only spelling/case errors in metric names.

Input: {question}
Output:"""
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=256,
    )
    return response.choices[0].message.content.strip()
