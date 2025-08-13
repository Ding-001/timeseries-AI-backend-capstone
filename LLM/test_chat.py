#!/usr/bin/env python3
"""Quick test of the IAQ LLM API"""

from openai import OpenAI

# Initialize client
client = OpenAI(
    api_key="test",
    base_url="https://else-ricky-image-plain.trycloudflare.com/v1"
)

# Test questions
questions = [
    "What is the CO2 level in room K-C27-106?",
    "What factors affect indoor air quality?",
    "Compare the humidity between K-C27-106 and K-C27-108",
    "Is room K-C27-110 comfortable?"
]

print("Testing IAQ LLM with sample questions...\n")
print("="*60)

for question in questions:
    print(f"\nQuestion: {question}")
    print("-"*40)
    
    try:
        response = client.chat.completions.create(
            model="iaq-model",
            messages=[{"role": "user", "content": question}],
            temperature=0.7,
            max_tokens=150
        )
        
        answer = response.choices[0].message.content
        print(f"Answer: {answer}")
        
    except Exception as e:
        print(f"Error: {e}")
    
    print("="*60)

print("\nTest complete!")