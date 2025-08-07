#!/usr/bin/env python3
"""
测试IAQ LLM API
"""
import requests
import json

def test_api():
    """测试API功能"""
    base_url = "http://localhost:8090"
    
    print("🧪 测试IAQ LLM API...")
    
    # 1. 测试健康检查
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        print(f"✅ 健康检查: {response.json()}")
    except Exception as e:
        print(f"❌ 健康检查失败: {e}")
        return
    
    # 2. 测试模型列表
    try:
        response = requests.get(f"{base_url}/v1/models", timeout=5)
        print(f"✅ 模型列表: {response.json()}")
    except Exception as e:
        print(f"❌ 模型列表失败: {e}")
    
    # 3. 测试聊天补全
    try:
        payload = {
            "model": "iaq-model",
            "messages": [
                {"role": "user", "content": "What is the CO2 level in room K-C27-106?"}
            ],
            "temperature": 0.7,
            "max_tokens": 100
        }
        
        response = requests.post(
            f"{base_url}/v1/chat/completions",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            message = result['choices'][0]['message']['content']
            print(f"✅ 聊天测试成功:")
            print(f"   问题: What is the CO2 level in room K-C27-106?")
            print(f"   回答: {message}")
            print(f"   用量: {result['usage']}")
        else:
            print(f"❌ 聊天测试失败: {response.status_code} - {response.text}")
    
    except Exception as e:
        print(f"❌ 聊天测试异常: {e}")
    
    print("\n🎯 API测试完成！")

if __name__ == "__main__":
    test_api()