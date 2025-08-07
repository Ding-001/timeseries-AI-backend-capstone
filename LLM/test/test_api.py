#!/usr/bin/env python3
"""
API测试脚本
测试OpenAI兼容接口的各种功能
"""
import requests
import json
from openai import OpenAI
import time

def test_health():
    """测试健康检查"""
    print("测试健康检查...")
    response = requests.get("http://localhost:8090/health")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    print()

def test_models():
    """测试模型列表"""
    print("测试模型列表...")
    response = requests.get("http://localhost:8090/v1/models")
    print(f"状态码: {response.status_code}")
    print(f"可用模型: {json.dumps(response.json(), indent=2)}")
    print()

def test_chat_basic():
    """测试基础聊天"""
    print("测试基础聊天...")
    
    client = OpenAI(
        api_key="test",
        base_url="http://localhost:8090/v1"
    )
    
    questions = [
        "What is the average CO2 in room K-C27-106?",
        "Compare temperature between K-C27-106 and K-C27-107",
        "Is room K-C27-108 comfortable?",
        "What are the humidity trends?",
        "Detect any abnormal readings"
    ]
    
    for q in questions[:2]:  # 测试前2个问题
        print(f"\n问题: {q}")
        start = time.time()
        
        response = client.chat.completions.create(
            model="iaq-model",
            messages=[{"role": "user", "content": q}],
            temperature=0.7,
            max_tokens=200
        )
        
        elapsed = time.time() - start
        print(f"回答: {response.choices[0].message.content}")
        print(f"耗时: {elapsed:.2f}秒")
        print(f"Token使用: {response.usage}")

def test_chat_stream():
    """测试流式输出"""
    print("\n测试流式输出...")
    
    client = OpenAI(
        api_key="test",
        base_url="http://localhost:8090/v1"
    )
    
    print("问题: 详细分析K-C27-106房间的所有指标")
    print("回答: ", end="")
    
    stream = client.chat.completions.create(
        model="iaq-model",
        messages=[
            {"role": "user", "content": "详细分析K-C27-106房间的所有指标"}
        ],
        stream=True,
        max_tokens=300
    )
    
    for chunk in stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
    print("\n")

def test_multi_turn():
    """测试多轮对话"""
    print("测试多轮对话...")
    
    client = OpenAI(
        api_key="test",
        base_url="http://localhost:8090/v1"
    )
    
    messages = [
        {"role": "user", "content": "What rooms are we monitoring?"},
    ]
    
    response = client.chat.completions.create(
        model="iaq-model",
        messages=messages
    )
    print(f"用户: {messages[-1]['content']}")
    print(f"助手: {response.choices[0].message.content}")
    
    messages.append(response.choices[0].message.model_dump())
    messages.append({"role": "user", "content": "What about their CO2 levels?"})
    
    response = client.chat.completions.create(
        model="iaq-model",
        messages=messages
    )
    print(f"用户: {messages[-1]['content']}")
    print(f"助手: {response.choices[0].message.content}")

def test_error_handling():
    """测试错误处理"""
    print("\n测试错误处理...")
    
    # 测试无效请求
    response = requests.post(
        "http://localhost:8090/v1/chat/completions",
        json={"invalid": "request"}
    )
    print(f"无效请求状态码: {response.status_code}")
    
    # 测试超长输入
    client = OpenAI(
        api_key="test",
        base_url="http://localhost:8090/v1"
    )
    
    try:
        response = client.chat.completions.create(
            model="iaq-model",
            messages=[{"role": "user", "content": "test " * 10000}],
            max_tokens=10
        )
    except Exception as e:
        print(f"超长输入错误: {e}")

def main():
    """运行所有测试"""
    print("=" * 50)
    print("IAQ LLM API 测试套件")
    print("=" * 50)
    print()
    
    try:
        # 基础测试
        test_health()
        test_models()
        
        # 功能测试
        test_chat_basic()
        test_chat_stream()
        test_multi_turn()
        
        # 错误处理
        test_error_handling()
        
        print("\n✅ 所有测试完成")
        
    except requests.exceptions.ConnectionError:
        print("❌ 错误: 无法连接到API服务器")
        print("请确保服务器已启动: cd scripts && ./deploy.sh")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    main()