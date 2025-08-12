#!/usr/bin/env python3
"""Improved chat client with repetition handling"""

from openai import OpenAI
import re

# Connect to API
client = OpenAI(
    api_key="test",
    base_url="https://cope-continued-innocent-cd.trycloudflare.com/v1"
)

def clean_response(text):
    """Remove repetitive patterns and clean response"""
    lines = text.split('\n')
    
    # Remove duplicate lines
    seen = set()
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        if line and line not in seen:
            seen.add(line)
            cleaned_lines.append(line)
    
    result = '\n'.join(cleaned_lines)
    
    # If response contains "Question:" or "Answer:", only take the first answer
    if "Answer:" in result:
        # Extract the first answer
        match = re.search(r'Answer:\s*([^Q\n]+)', result)
        if match:
            result = match.group(1).strip()
    elif "Question:" in result:
        # If there are questions in response, take text before questions
        result = result.split("Question:")[0].strip()
    
    # Limit response length if repetitive
    sentences = result.split('.')
    if len(sentences) > 3:
        # Check if sentences are similar
        if len(set(sentences[:3])) < 2:  # Too repetitive
            result = sentences[0] + '.'
    
    return result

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
            temperature=0.5,  # Lower temperature to reduce randomness
            max_tokens=100,   # Shorter response to avoid repetition
            top_p=0.9,
            frequency_penalty=0.5,  # Penalize repetition
            presence_penalty=0.3    # Encourage new topics
        )
        
        answer = response.choices[0].message.content
        answer = clean_response(answer)
        
        print(f"\nBot: {answer}")
        messages.append({"role": "assistant", "content": answer})
        
        # Keep only last 6 messages (3 exchanges)
        if len(messages) > 6:
            messages = messages[-6:]
            
    except Exception as e:
        print(f"Error: {e}")
        if messages and messages[-1]["role"] == "user":
            messages.pop()