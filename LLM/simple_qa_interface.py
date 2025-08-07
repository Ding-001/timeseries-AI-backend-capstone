#!/usr/bin/env python3
"""
简单的问答测试界面
基于真实IAQ数据进行对话
"""

import requests
import json
import sys
from pathlib import Path

class SimpleQAInterface:
    def __init__(self):
        self.base_url = "http://localhost:8002"
        self.file_id = None
        self.conversation_history = []
        
    def load_file_id(self):
        """加载文件ID"""
        try:
            with open('real_data_file_id.txt', 'r') as f:
                self.file_id = f.read().strip()
            return True
        except FileNotFoundError:
            print("❌ File ID not found. Please upload data first using: python upload_real_data.py")
            return False
    
    def check_server_status(self):
        """检查服务器状态"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                print("✅ LLM Server is running")
                return True
            else:
                print(f"❌ Server error: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Cannot connect to server: {e}")
            print("Please start the server with: python -m app.main")
            return False
    
    def ask_question(self, question):
        """向系统提问"""
        print(f"\n🤔 You: {question}")
        
        # 使用智能分析API
        request_data = {
            "file_id": self.file_id,
            "question": question,
            "include_visualization": True,
            "user_id": "qa_test_user"
        }
        
        try:
            print("🤖 Thinking...")
            response = requests.post(
                f"{self.base_url}/api/analysis/intelligent",
                json=request_data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # 显示完整的响应结构（调试用）
                print("\n🔍 Debug - Full Response:")
                print(json.dumps(result, indent=2, ensure_ascii=False))
                
                # 提取分析结果
                analysis = result.get('analysis', {})
                
                # 显示主要回答
                main_summary = result.get('summary', 'No response generated')
                analysis_summary = analysis.get('summary', '')
                
                if analysis_summary and analysis_summary != main_summary:
                    print(f"💡 Analysis: {analysis_summary}")
                print(f"💡 Summary: {main_summary}")
                
                # 显示洞察
                insights = analysis.get('insights', [])
                if insights:
                    print(f"\n📊 Key Insights ({len(insights)} found):")
                    for i, insight in enumerate(insights, 1):
                        print(f"   {i}. {insight}")
                else:
                    print(f"\n📊 No specific insights generated")
                
                # 显示可视化信息
                visualization = result.get('visualization', {})
                if visualization:
                    print(f"\n📈 Visualization created:")
                    print(f"   • Type: {visualization.get('chart_type', 'unknown')}")
                    print(f"   • Description: {visualization.get('description', 'Chart generated')}")
                    print(f"   • File: {visualization.get('chart_path', 'unknown')}")
                
                # 显示执行日志
                execution_log = result.get('execution_log', [])
                if execution_log:
                    print(f"\n⚙️  Execution Details:")
                    for log in execution_log:
                        agent = log.get('agent', 'Unknown')
                        task = log.get('task', 'unknown')
                        success = '✅' if log.get('success') else '❌'
                        time = log.get('execution_time', 0)
                        print(f"   {success} {agent}: {task} ({time:.3f}s)")
                
                # 显示总执行时间
                total_time = result.get('total_execution_time', 0)
                print(f"\n⏱️  Total response time: {total_time:.3f}s")
                
                return True
                
            else:
                print(f"❌ Analysis failed: {response.status_code}")
                print(f"Error: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Question failed: {e}")
            return False
    
    def run_interactive_mode(self):
        """运行交互模式"""
        print("\n" + "=" * 60)
        print("🎯 Interactive Q&A Mode")
        print("=" * 60)
        print("💡 Ask questions about your IAQ data in English")
        print("💡 Type 'quit' or 'exit' to stop")
        print("💡 Type 'help' for example questions")
        print("=" * 60)
        
        while True:
            try:
                question = input("\n🤔 Your question: ").strip()
                
                if question.lower() in ['quit', 'exit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                if question.lower() == 'help':
                    self.show_example_questions()
                    continue
                
                if not question:
                    print("Please enter a question.")
                    continue
                
                self.ask_question(question)
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
    
    def show_example_questions(self):
        """显示示例问题"""
        examples = [
            "What are the temperature patterns in this building?",
            "Which rooms have the highest CO2 levels?",
            "How does humidity vary across different spaces?",
            "Are there any concerning air quality issues?",
            "What time periods show the most occupancy?",
            "Compare the air quality between different rooms",
            "What trends do you see in the environmental data?",
            "Are there any outliers or unusual patterns?"
        ]
        
        print("\n💡 Example questions you can ask:")
        for i, example in enumerate(examples, 1):
            print(f"   {i}. {example}")

def main():
    interface = SimpleQAInterface()
    
    print("🏠 Simple IAQ Data Q&A Interface")
    print("=" * 50)
    
    # 检查服务器状态
    if not interface.check_server_status():
        return
    
    # 加载文件ID
    if not interface.load_file_id():
        return
    
    print(f"📋 Loaded file ID: {interface.file_id}")
    
    if len(sys.argv) > 1:
        # 命令行模式 - 直接回答问题
        question = " ".join(sys.argv[1:])
        interface.ask_question(question)
    else:
        # 交互模式
        interface.run_interactive_mode()

if __name__ == "__main__":
    main()