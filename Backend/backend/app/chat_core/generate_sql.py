# 本文件对应需求：
# 4. sql查询分析数据
# - 问题涉及数值，调用llm自动生成sql
# - prompt中带上表结构，确保llm生成语法正确的sql

import os
from openai import OpenAI


def generate_sql(question: str, schema: str, model: str = "gpt-4o") -> str:
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = f"""
Generate PostgreSQL SELECT for IAQ analysis. Return only SQL.

IMPORTANT: Do NOT include any markdown code block markers (such as ```sql or ```), only output the SQL statement itself, nothing else.

RULES:
1. Metrics (case-sensitive): 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'
2. Temperature: WHERE metric IN ('Temp1', 'Temp2') | Dates: (ts AT TIME ZONE 'Australia/Sydney')::date = 'YYYY-MM-DD' | Times: ts >= 'YYYY-MM-DD HH:MM:SS'
3. Filters: space = 'K-C27-XXX', level = 'G'/'L1'/'L2' | Aggregations: AVG/MAX/MIN/COUNT(*)
4. Single records: ORDER BY ts DESC LIMIT N | Aggregations: No ORDER BY ts unless ts in GROUP BY
5. Context-aware: Location questions after highest/lowest include complete data (space, metric, value, ts)
6. For any date-based filtering, always use: (ts AT TIME ZONE 'Australia/Sydney')::date = 'YYYY-MM-DD'
   Example: WHERE (ts AT TIME ZONE 'Australia/Sydney')::date = '2025-01-01'

PATTERNS by keywords:
• Time range/period/duration/span → SELECT MIN(ts), MAX(ts) FROM iaq_fact
• Trend/pattern/change over time → SELECT ts, metric, value FROM iaq_fact ORDER BY ts
• Daily trends → SELECT (ts AT TIME ZONE 'Australia/Sydney')::date, AVG(value) FROM iaq_fact GROUP BY (ts AT TIME ZONE 'Australia/Sydney')::date ORDER BY (ts AT TIME ZONE 'Australia/Sydney')::date
• Current values → SELECT * FROM iaq_fact WHERE conditions ORDER BY ts DESC LIMIT 1
• Highest/lowest → SELECT space, metric, value, ts FROM iaq_fact ORDER BY value DESC/ASC LIMIT 1
• Room aggregation → SELECT space, AVG(value) FROM iaq_fact GROUP BY space

Schema: {schema}
Question: {question}
"""
    response = openai_client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=200,
        temperature=0,
    )
    return response.choices[0].message.content.strip()


# 示例用法
if __name__ == "__main__":
    schema = '''
Table name: iaq_fact
Fields:
- id: INTEGER (primary key, auto-increment)
- ts: TIMESTAMPTZ (indexed)
- building: TEXT (can be NULL)
- space: TEXT (indexed, format: K-C27-XXX)
- level: TEXT (LG, G, L1, L2, etc.)
- metric: TEXT (indexed, values: CO2, Humidity, Temp1, Temp2, Occupancy)
- value: NUMERIC
- kafka_offset: INTEGER (can be NULL)
- created_at: TIMESTAMPTZ
'''
    question = "A101最近一周的CO2均值是多少？"
    print(generate_sql(question, schema))
