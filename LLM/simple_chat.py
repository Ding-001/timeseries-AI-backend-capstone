#!/usr/bin/env python3
"""Simple chat client for IAQ LLM"""

from openai import OpenAI

# Connect to API
client = OpenAI(
    api_key="test",
    base_url="https://cope-continued-innocent-cd.trycloudflare.com/v1"
)

print("IAQ Chat (type 'quit' to exit)")
print("-" * 40)

messages = []

while True:
    user_input = input("\nYou: ").strip()
    
    if user_input.lower() in ['quit', 'exit']:
        print("Bye!")
        break
    
    if not user_input:
        continue
    
    messages.append({"role": "user", "content": user_input})
    
    try:
        response = client.chat.completions.create(
            model="iaq-model",
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        answer = response.choices[0].message.content
        print(f"\nBot: {answer}")
        messages.append({"role": "assistant", "content": answer})
        
        # Keep only last 10 messages
        if len(messages) > 10:
            messages = messages[-10:]
            
    except Exception as e:
        print(f"Error: {e}")
        messages.pop()  # Remove failed message