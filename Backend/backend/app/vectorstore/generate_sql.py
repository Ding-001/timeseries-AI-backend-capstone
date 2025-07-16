# 本文件对应需求：
# 4. sql查询分析数据
# - 问题涉及数值，调用llm自动生成sql
# - prompt中带上表结构，确保llm生成语法正确的sql

import os
from openai import OpenAI


def generate_sql(question: str, schema: str) -> str:
    openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = f"""
Generate a PostgreSQL SELECT statement based on the question and schema.

Key rules:
- Use date(ts) = 'YYYY-MM-DD' for daily queries
- Filter metrics with WHERE metric = 'MetricName'
- For floor queries: space LIKE 'K-C27-X%' (X = floor number)
- For floor grouping: use CASE WHEN with space patterns

Schema: {schema}
Question: {question}

Return only SQL:
    """
    try:
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,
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
表名: iaq_fact
字段:
- ts: TIMESTAMPTZ
- space: TEXT
- metric: TEXT
- value: NUMERIC
主键: (ts, space, metric)
'''
    question = "A101最近一周的CO2均值是多少？"
    print(generate_sql(question, schema))
