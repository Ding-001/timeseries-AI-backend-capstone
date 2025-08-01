#!/usr/bin/env python3
"""
真实GPU LLM对话测试工具
Test Real GPU LLM with uploaded CSV data
"""

import sys
import requests
import json
from pathlib import Path

def test_chat_with_csv():
    """测试带CSV数据的对话功能"""
    
    # 使用已上传的文件ID
    file_id = "709c7fe6-f025-4d24-98d1-ff4302362e91"
    
    print("🚀 Testing Real GPU LLM with CSV Data")
    print("=" * 50)
    print(f"📁 Using file ID: {file_id}")
    print(f"🤖 Model: llama2:7b")
    print(f"🎯 GPU: RTX 3060 12GB")
    print()
    
    # 启动对话循环
    while True:
        try:
            question = input("🤔 Your question (or 'quit'): ").strip()
            
            if question.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not question:
                continue
            
            print("💭 Thinking...")
            
            # 调用API
            response = requests.post(
                "http://localhost:8002/api/analysis/intelligent",
                json={
                    "file_id": file_id,
                    "question": question,
                    "include_visualization": True,
                    "user_id": "test_user"
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                
                print("\n" + "="*50)
                print("🤖 LLM Response:")
                print("-" * 30)
                print(result.get('insights', 'No insights available'))
                
                if result.get('charts'):
                    print("\n📊 Generated Charts:")
                    for chart in result['charts']:
                        print(f"   📈 {chart}")
                
                if result.get('execution_summary'):
                    print(f"\n⏱️  Execution time: {result['execution_summary'].get('total_time', 'N/A')}")
                
                print("="*50 + "\n")
                
            else:
                print(f"❌ Error: {response.status_code}")
                if response.text:
                    print(f"Details: {response.text}")
                    
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def test_simple_ollama():
    """测试基础Ollama连接"""
    print("🧪 Testing Basic Ollama Connection")
    print("-" * 40)
    
    try:
        # 测试模型列表
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get('models', [])
            print(f"✅ Ollama connected, found {len(models)} models")
            for model in models:
                print(f"   📦 {model['name']} ({model.get('size', 'unknown size')})")
        
        # 测试简单对话
        print("\n💬 Testing simple chat...")
        chat_response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama2:7b",
                "prompt": "What is IAQ data analysis? Answer in 2 sentences.",
                "stream": False
            },
            timeout=30
        )
        
        if chat_response.status_code == 200:
            result = chat_response.json()
            print("✅ LLM Response:")
            print(f"   {result.get('response', 'No response')}")
        else:
            print(f"❌ Chat failed: {chat_response.status_code}")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")

def check_system_status():
    """检查系统整体状态"""
    print("🏥 System Health Check")
    print("-" * 30)
    
    try:
        # 检查FastAPI服务
        response = requests.get("http://localhost:8002/system/status", timeout=10)
        if response.status_code == 200:
            status = response.json()
            print("✅ FastAPI Service: Running")
            print(f"   🤖 Agents: {len(status.get('agents', {}))}")
            print(f"   📊 LLM: {status.get('llm_status', 'Unknown')}")
        else:
            print("❌ FastAPI Service: Not running")
            print("   Please start: python -m app.main")
            
    except Exception as e:
        print(f"❌ FastAPI Service: {e}")

def main():
    """主函数"""
    print("🔬 Real GPU LLM Test Suite")
    print("=" * 50)
    
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        
        if mode == "ollama":
            test_simple_ollama()
        elif mode == "status":
            check_system_status()
        elif mode == "chat":
            test_chat_with_csv()
        else:
            print("Usage: python test_real_llm.py [ollama|status|chat]")
    else:
        # 默认全面测试
        print("🔍 Running full test suite...\n")
        
        test_simple_ollama()
        print()
        check_system_status()
        print()
        
        choice = input("💬 Start interactive chat with CSV data? (y/n): ").strip().lower()
        if choice in ['y', 'yes']:
            test_chat_with_csv()

if __name__ == "__main__":
    main()