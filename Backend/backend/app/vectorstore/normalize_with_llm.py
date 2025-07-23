import os
from openai import OpenAI

# 在环境变量中设置OPENAI_API_KEY


def normalize_metrics_with_llm(question: str) -> str:
    prompt = f"""
Standardize these metric names in the question:
- CO2 (carbon dioxide)
- Humidity (moisture)
- Temperature, Temp1, Temp2 (temperature sensors)
- Occupancy (people count)

Keep all other words unchanged (especially room numbers, floor numbers, dates).
Only fix spelling/case errors in metric names.

Examples:
- "co2 level" → "CO2 level"
- "temperature data" → "temperature data" 
- "temp in room 101" → "temperature in room 101"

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
