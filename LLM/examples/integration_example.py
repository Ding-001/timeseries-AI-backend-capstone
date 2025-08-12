#!/usr/bin/env python3
"""
Integration example: How to use locally deployed IAQ LLM in existing backend

This file demonstrates how to switch existing backend from OpenAI API to locally deployed model,
maintaining exactly the same code logic, only modifying the API address.
"""
import os
from openai import OpenAI

# =============================================================================
# Option 1: Environment variable configuration (Recommended)
# =============================================================================
print("Option 1: Environment variable configuration")
print("=" * 50)

# Set in docker-compose.yml or .env file:
# OPENAI_API_KEY=any-key-you-want
# OPENAI_BASE_URL=https://shows-trading-massage-motels.trycloudflare.com/v1

# Original code doesn't need to change at all:
client_env = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "test-key"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
)

# =============================================================================
# Option 2: Direct modification of existing files (Simplest)
# =============================================================================
print("\nOption 2: Direct modification of existing files")
print("=" * 50)

# In Backend/backend/app/chat_core/openai_client.py:
# Change line 3 to:
client_direct = OpenAI(
    api_key="any-key",  # Fill in anything
    base_url="https://else-ricky-image-plain.trycloudflare.com/v1"  # New tunnel address
)

# =============================================================================
# Option 3: Simulate existing backend calling methods
# =============================================================================
print("\nOption 3: Fully compatible with existing backend")
print("=" * 50)

def test_existing_backend_style():
    """
    Simulate calling methods in existing backend
    These codes are exactly the same as the logic in the backend
    """
    
    # 1. Simulate classify_intent.py call
    print("\nTesting intent classification...")
    def classify_intent_demo(question: str, model: str = "iaq-model") -> str:
        """Same logic as backend classify_intent.py"""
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
        
        # Use local model (exactly the same as original code logic)
        resp = client_direct.chat.completions.create(
            model=model,  # Change to "iaq-model" here
            messages=messages,
            max_tokens=5,
            temperature=0
        )
        intent = resp.choices[0].message.content.strip().lower()
        return intent if intent in {"sql", "predict", "visualize", "chat"} else "chat"
    
    # Test intent classification
    test_question = "What is the average CO2 in room K-C27-106?"
    intent = classify_intent_demo(test_question)
    print(f"   Question: {test_question}")
    print(f"   Intent: {intent}")
    
    # 2. Simulate generate_sql.py call
    print("\nTesting SQL generation...")
    def generate_sql_demo(question: str, schema: str, model: str = "iaq-model") -> str:
        """Same logic as backend generate_sql.py"""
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
            model=model,  # Change to "iaq-model" here
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0,
        )
        return response.choices[0].message.content.strip()
    
    # Test SQL generation
    schema = "iaq_fact_v2(space_identifier, metric, value, timeslot)"
    sql = generate_sql_demo(test_question, schema)
    print(f"   Generated SQL: {sql}")
    
    # 3. Test normal conversation
    print("\nTesting IAQ professional conversation...")
    response = client_direct.chat.completions.create(
        model="iaq-model",
        messages=[
            {"role": "user", "content": "Explain what good indoor air quality means"}
        ],
        max_tokens=100,
        temperature=0.7
    )
    print(f"   Answer: {response.choices[0].message.content}")

# =============================================================================
# Specific modification guide
# =============================================================================
print("\nSpecific modification guide")
print("=" * 50)

modification_guide = """
Backend file modification guide:

1. Environment variable method (Recommended):
   In docker-compose.yml, find the backend service, modify environment variables:
   
   backend:
     environment:
       # Comment out the original
       # - OPENAI_API_KEY=${OPENAI_API_KEY}
       
       # Change to our service
       - OPENAI_API_KEY=any-key-you-want
       - OPENAI_BASE_URL=https://else-ricky-image-plain.trycloudflare.com/v1

2. Direct modification method:
   Modify file: Backend/backend/app/chat_core/openai_client.py
   
   Original code:
   openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
   
   Change to:
   openai_client = OpenAI(
       api_key="any-key",
       base_url="https://else-ricky-image-plain.trycloudflare.com/v1"
   )

3. Model names that need to be modified:
   All model names in calls should be changed to "iaq-model":
   - classify_intent.py: model="iaq-model" 
   - generate_sql.py: model="iaq-model"
   - Other files with gpt-4o should all be changed to iaq-model

Advantages after modification:
   - Completely free, no API costs
   - Optimized for IAQ data
   - Faster response (local inference)
   - More secure data privacy (not sent to OpenAI)
"""

print(modification_guide)

# =============================================================================
# Test connection
# =============================================================================
print("\nTesting connection")
print("=" * 50)

try:
    # Test health check
    import requests
    health_response = requests.get("http://localhost:8090/health", timeout=5)
    print(f"Local service status: {health_response.json()}")
    
    # Test API call
    test_response = client_direct.chat.completions.create(
        model="iaq-model",
        messages=[{"role": "user", "content": "Hello, are you working?"}],
        max_tokens=50
    )
    print(f"API call successful: {test_response.choices[0].message.content[:100]}...")
    
    print("\nIntegration ready! Your partner can modify the backend code according to the above guide")
    
except Exception as e:
    print(f"Connection failed: {e}")
    print("Please ensure API service is running: python serve/server.py")

if __name__ == "__main__":
    test_existing_backend_style()