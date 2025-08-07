#!/usr/bin/env python3
"""
集成示例：如何在现有后端中使用本地部署的IAQ LLM

这个文件演示了如何将现有后端从OpenAI API切换到本地部署的模型，
保持完全相同的代码逻辑，只修改API地址。
"""
import os
from openai import OpenAI

# =============================================================================
# 方案1：环境变量配置（推荐）
# =============================================================================
print("🌟 方案1：环境变量配置")
print("=" * 50)

# 在docker-compose.yml或.env文件中设置：
# OPENAI_API_KEY=any-key-you-want
# OPENAI_BASE_URL=https://shows-trading-massage-motels.trycloudflare.com/v1

# 原有代码完全不用改：
client_env = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "test-key"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
)

# =============================================================================
# 方案2：直接修改现有文件（最简单）
# =============================================================================
print("\n🔧 方案2：直接修改现有文件")
print("=" * 50)

# 在 Backend/backend/app/chat_core/openai_client.py 中：
# 将第3行改为：
client_direct = OpenAI(
    api_key="any-key",  # 随便填写
    base_url="https://shows-trading-massage-motels.trycloudflare.com/v1"  # 新的隧道地址
)

# =============================================================================
# 方案3：模拟现有后端的调用方式
# =============================================================================
print("\n🎯 方案3：完全兼容现有后端")
print("=" * 50)

def test_existing_backend_style():
    """
    模拟现有后端中的调用方式
    这些代码与后端中的逻辑完全一致
    """
    
    # 1. 模拟 classify_intent.py 的调用
    print("\n📋 测试意图分类...")
    def classify_intent_demo(question: str, model: str = "iaq-model") -> str:
        """与后端 classify_intent.py 相同的逻辑"""
        system_prompt = (
            "You are an IAQ intent classifier.\\n"
            "Return ONLY one of: sql, predict, visualize, chat.\\n"
            "Rules:\\n"
            "- sql: asks for specific historical data/metrics.\\n"
            "- predict: asks about future values (forecast).\\n"
            "- visualize: requests charts/plots.\\n"
            "- chat: conceptual or explanatory questions."
        )
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ]
        
        # 使用本地模型（与原代码逻辑完全相同）
        resp = client_direct.chat.completions.create(
            model=model,  # 这里改为 "iaq-model"
            messages=messages,
            max_tokens=5,
            temperature=0
        )
        intent = resp.choices[0].message.content.strip().lower()
        return intent if intent in {"sql", "predict", "visualize", "chat"} else "chat"
    
    # 测试意图分类
    test_question = "What is the average CO2 in room K-C27-106?"
    intent = classify_intent_demo(test_question)
    print(f"   问题: {test_question}")
    print(f"   意图: {intent}")
    
    # 2. 模拟 generate_sql.py 的调用
    print("\\n🔍 测试SQL生成...")
    def generate_sql_demo(question: str, schema: str, model: str = "iaq-model") -> str:
        """与后端 generate_sql.py 相同的逻辑"""
        prompt = f"""
        Generate PostgreSQL SELECT for IAQ analysis. Return only SQL.
        
        RULES:
        1. Metrics: 'CO2', 'Humidity', 'Temp1', 'Temp2', 'Occupancy'
        2. Filters: space_identifier = 'K-C27-XXX'
        3. Aggregations: AVG/MAX/MIN/COUNT(*)
        
        Schema: {schema}
        Question: {question}
        """
        
        response = client_direct.chat.completions.create(
            model=model,  # 这里改为 "iaq-model"
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0,
        )
        return response.choices[0].message.content.strip()
    
    # 测试SQL生成
    schema = "iaq_fact_v2(space_identifier, metric, value, timeslot)"
    sql = generate_sql_demo(test_question, schema)
    print(f"   生成SQL: {sql}")
    
    # 3. 测试普通对话
    print("\\n💬 测试IAQ专业对话...")
    response = client_direct.chat.completions.create(
        model="iaq-model",
        messages=[
            {"role": "user", "content": "Explain what good indoor air quality means"}
        ],
        max_tokens=100,
        temperature=0.7
    )
    print(f"   回答: {response.choices[0].message.content}")

# =============================================================================
# 具体的修改指南
# =============================================================================
print("\\n📝 具体修改指南")
print("=" * 50)

modification_guide = """
🎯 后端文件修改指南：

1️⃣ 环境变量方式（推荐）：
   在 docker-compose.yml 中找到 backend 服务，修改环境变量：
   
   backend:
     environment:
       # 注释掉原来的
       # - OPENAI_API_KEY=${OPENAI_API_KEY}
       
       # 改为我们的服务
       - OPENAI_API_KEY=any-key-you-want
       - OPENAI_BASE_URL=https://shows-trading-massage-motels.trycloudflare.com/v1

2️⃣ 直接修改方式：
   修改文件：Backend/backend/app/chat_core/openai_client.py
   
   原代码：
   openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
   
   改为：
   openai_client = OpenAI(
       api_key="any-key",
       base_url="https://shows-trading-massage-motels.trycloudflare.com/v1"
   )

3️⃣ 需要修改的模型名称：
   所有调用中的模型名称改为 "iaq-model"：
   - classify_intent.py: model="iaq-model" 
   - generate_sql.py: model="iaq-model"
   - 其他文件中的 gpt-4o 都改为 iaq-model

✅ 修改后的优势：
   - 完全免费，无API费用
   - 针对IAQ数据优化
   - 响应速度更快（本地推理）
   - 数据隐私更安全（不发送到OpenAI）
"""

print(modification_guide)

# =============================================================================
# 测试连接
# =============================================================================
print("\\n🧪 测试连接")
print("=" * 50)

try:
    # 测试健康检查
    import requests
    health_response = requests.get("http://localhost:8090/health", timeout=5)
    print(f"✅ 本地服务状态: {health_response.json()}")
    
    # 测试API调用
    test_response = client_direct.chat.completions.create(
        model="iaq-model",
        messages=[{"role": "user", "content": "Hello, are you working?"}],
        max_tokens=50
    )
    print(f"✅ API调用成功: {test_response.choices[0].message.content[:100]}...")
    
    print("\\n🎉 集成准备就绪！你的伙伴可以按照上述指南修改后端代码")
    
except Exception as e:
    print(f"❌ 连接失败: {e}")
    print("请确保API服务正在运行：python serve/server.py")

if __name__ == "__main__":
    test_existing_backend_style()