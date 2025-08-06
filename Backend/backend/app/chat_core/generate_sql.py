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

    CRITICAL RULE: ALWAYS use DATE_TRUNC('hour', timeslot) for time-based queries to aggregate 15-minute data to hourly data.

    RULES:
    1. Metrics (case-sensitive): 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'
    2. Temperature: WHERE metric IN ('Temp1', 'Temp2') | Dates: (timeslot AT TIME ZONE 'Australia/Sydney')::date = 'YYYY-MM-DD' | Times: timeslot >= 'YYYY-MM-DD HH:MM:SS'
    3. Filters: space_identifier = 'K-C27-XXX', level = 'G'/'L1'/'L2' | Aggregations: AVG/MAX/MIN/COUNT(*)
    4. Single records: ORDER BY timeslot DESC LIMIT N | Aggregations: No ORDER BY timeslot unless timeslot in GROUP BY
    5. Context-aware: Location questions after highest/lowest include complete data (space_identifier, metric, value, timeslot)
    6. For any date-based filtering, always use: (timeslot AT TIME ZONE 'Australia/Sydney')::date = 'YYYY-MM-DD'
    Example: WHERE (timeslot AT TIME ZONE 'Australia/Sydney')::date = '2025-01-01'

    PATTERNS by keywords:
    • Time range/period/duration/span → SELECT MIN(timeslot), MAX(timeslot) FROM iaq_fact_v2
    • Trend/pattern/change over time → SELECT DATE_TRUNC('hour', timeslot) as hour_slot, metric, AVG(value) as avg_value FROM iaq_fact_v2 GROUP BY DATE_TRUNC('hour', timeslot), metric ORDER BY hour_slot DESC LIMIT 200
    • Daily trends → SELECT (timeslot AT TIME ZONE 'Australia/Sydney')::date, AVG(value) FROM iaq_fact_v2 GROUP BY (timeslot AT TIME ZONE 'Australia/Sydney')::date ORDER BY (timeslot AT TIME ZONE 'Australia/Sydney')::date
    • Current values → SELECT * FROM iaq_fact_v2 WHERE conditions ORDER BY timeslot DESC LIMIT 20
    • Highest/lowest → SELECT space_identifier, metric, value, timeslot FROM iaq_fact_v2 ORDER BY value DESC/ASC LIMIT 10
    • Room aggregation → SELECT space_identifier, AVG(value) FROM iaq_fact_v2 GROUP BY space_identifier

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
Table name: iaq_fact_v2
Fields:
- id: SERIAL (primary key, auto-increment)
- timeslot: TIMESTAMP NOT NULL (UTC time, timezone-naive, accurate to the second; indexed)
- space_identifier: VARCHAR(50) NOT NULL (space identifier like 'K-C27-101' or 'K-C27-G01'; indexed)
- level: VARCHAR(10) (level identifier: LG=lower ground, G=ground, L1=1st floor, L2=2nd floor, etc.)
- building_identifier: VARCHAR(50) (building identifier; can be NULL)
- metric: VARCHAR(50) NOT NULL (exact values: 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'; indexed)
- value: DECIMAL(10,2) (measurement value)
- kafka_offset: BIGINT (Kafka message offset; can be NULL)
- source: VARCHAR(50) DEFAULT 'kafka' (data source)
- created_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (insertion timestamp)
- updated_at: TIMESTAMP DEFAULT CURRENT_TIMESTAMP (update timestamp)
'''
    question = "A101最近一周的CO2均值是多少？"
    print(generate_sql(question, schema))
