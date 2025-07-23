# 本文件对应需求：
# 4. sql查询分析数据
# - 问题涉及数值，调用llm自动生成sql
# - prompt中带上表结构，确保llm生成语法正确的sql

import os
from openai import OpenAI


def generate_sql(question: str, schema: str) -> str:
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = f"""
Generate PostgreSQL SELECT statement for IAQ (Indoor Air Quality) data analysis.

IMPORTANT RULES:
1. Metric names (case-sensitive): 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'
2. Temperature queries: Use WHERE metric IN ('Temp1', 'Temp2') for general temperature
3. Date filtering: Use date(ts) = 'YYYY-MM-DD' for specific dates
4. Time filtering: Use ts >= 'YYYY-MM-DD HH:MM:SS' for time ranges
5. Space filtering: Use space = 'K-C27-XXX' for specific rooms
6. Level filtering: Use level = 'G'/'L1'/'L2' etc. for floors
7. Common aggregations: AVG(value), MAX(value), MIN(value), COUNT(*)
8. For single records: ORDER BY ts DESC LIMIT N
9. For aggregations: No ORDER BY ts unless ts is in GROUP BY or aggregated

Common query patterns:
- Current values: SELECT * FROM iaq_fact WHERE metric = 'CO2' AND space = 'K-C27-101' ORDER BY ts DESC LIMIT 1
- Aggregation by space: SELECT space, AVG(value) FROM iaq_fact WHERE metric = 'CO2' GROUP BY space
- Aggregation by level: SELECT level, AVG(value) FROM iaq_fact WHERE metric = 'CO2' GROUP BY level
- Temperature data: SELECT * FROM iaq_fact WHERE metric IN ('Temp1', 'Temp2') AND space = 'K-C27-101' ORDER BY ts DESC

Schema: {schema}
Question: {question}

Return only the SQL statement:
    """
    try:
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0
        )
        sql = response.choices[0].message.content.strip()
        print(sql)
        return sql
    except Exception as e:
        # 返回空字符串或自定义错误信息，防止主流程崩溃
        return f"-- SQL generation failed: {e}"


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
