#!/usr/bin/env python3
"""
测试英文响应功能
验证LLM生成的内容使用英文
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.model_manager import ModelManager

async def test_english_responses():
    """测试英文响应"""
    print("🔤 Testing English Response Generation")
    print("=" * 50)
    
    model_manager = ModelManager()
    
    # 测试1: 基础文本补全
    print("\n📝 Test 1: Basic Text Completion")
    prompt = "The main factors affecting indoor air quality are"
    response = await model_manager.generate_completion(prompt, max_tokens=50)
    print(f"Prompt: {prompt}")
    print(f"Response: {response}")
    print(f"✅ Response is in English: {is_english_response(response)}")
    
    # 测试2: 聊天补全
    print("\n💬 Test 2: Chat Completion") 
    messages = [
        {"role": "system", "content": "You are an IAQ expert. Respond in English only."},
        {"role": "user", "content": "What is the ideal temperature range for office buildings?"}
    ]
    chat_response = await model_manager.generate_chat_completion(messages, max_tokens=60)
    print(f"User: {messages[1]['content']}")
    print(f"Assistant: {chat_response}")
    print(f"✅ Response is in English: {is_english_response(chat_response)}")
    
    # 测试3: 流式响应
    print("\n🌊 Test 3: Streaming Response")
    stream_prompt = "Benefits of proper ventilation include"
    print(f"Prompt: {stream_prompt}")
    print("Streaming response: ", end="")
    
    full_response = ""
    async for chunk in model_manager.generate_streaming_completion(stream_prompt, max_tokens=30):
        print(chunk, end="", flush=True)
        full_response += chunk
        
    print()
    print(f"✅ Streaming response is in English: {is_english_response(full_response)}")
    
    # 测试4: 专业术语响应
    print("\n🔬 Test 4: Technical Terminology")
    tech_messages = [
        {"role": "system", "content": "You are a building engineer. Use technical English terms."},
        {"role": "user", "content": "Explain HVAC system efficiency"}
    ]
    tech_response = await model_manager.generate_chat_completion(tech_messages, max_tokens=40)
    print(f"Technical question: {tech_messages[1]['content']}")
    print(f"Technical response: {tech_response}")
    print(f"✅ Technical response is in English: {is_english_response(tech_response)}")
    
    await model_manager.cleanup()
    print("\n🎯 English Response Testing Complete!")

def is_english_response(text: str) -> bool:
    """简单检查响应是否为英文"""
    if not text:
        return False
        
    # 检查是否包含中文字符
    chinese_chars = any('\u4e00' <= char <= '\u9fff' for char in text)
    
    # 检查是否包含常见英文词汇
    english_indicators = ['the', 'and', 'or', 'in', 'on', 'at', 'to', 'for', 'of', 'is', 'are', 'Mock']
    has_english = any(word in text.lower() for word in english_indicators)
    
    return not chinese_chars and has_english

async def main():
    await test_english_responses()

if __name__ == "__main__":
    asyncio.run(main())