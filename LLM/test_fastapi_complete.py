"""
测试完整的FastAPI多智能体应用
"""

import asyncio
import httpx
import json
from typing import Dict, Any


class FastAPITester:
    """FastAPI应用测试器"""
    
    def __init__(self, base_url: str = "http://localhost:8002"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def test_root_endpoint(self):
        """测试根端点"""
        print("🏠 Testing root endpoint...")
        try:
            response = await self.client.get(f"{self.base_url}/")
            if response.status_code == 200:
                data = response.json()
                print("✅ Root endpoint working")
                print(f"   Service: {data.get('service')}")
                print(f"   Version: {data.get('version')}")
                print(f"   Agents: {len(data.get('agents', []))}")
                return True
            else:
                print(f"❌ Root endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Root endpoint error: {e}")
            return False
    
    async def test_health_check(self):
        """测试健康检查"""
        print("\n🏥 Testing health check...")
        try:
            response = await self.client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                print("✅ Health check working")
                print(f"   Status: {data.get('status')}")
                print(f"   Agents ready: {data.get('agents_ready', 0)}")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health check error: {e}")
            return False
    
    async def test_system_status(self):
        """测试系统状态"""
        print("\n📊 Testing system status...")
        try:
            response = await self.client.get(f"{self.base_url}/system/status")
            if response.status_code == 200:
                data = response.json()
                print("✅ System status working")
                print(f"   Status: {data.get('status')}")
                print(f"   Agents ready: {data.get('system_info', {}).get('agents_ready')}")
                print(f"   Total collaborations: {data.get('system_info', {}).get('total_collaborations')}")
                return True, data
            else:
                print(f"❌ System status failed: {response.status_code}")
                return False, None
        except Exception as e:
            print(f"❌ System status error: {e}")
            return False, None
    
    async def test_file_upload(self):
        """测试文件上传"""
        print("\n📤 Testing file upload...")
        try:
            test_csv = """timestamp,temperature,humidity,co2,occupancy
2024-01-01 10:00,22.5,45.2,850,25
2024-01-01 11:00,23.1,48.7,920,30
2024-01-01 12:00,21.8,52.1,780,28
2024-01-01 13:00,24.2,44.8,1050,35
2024-01-01 14:00,22.9,49.1,890,27"""
            
            upload_data = {
                "csv_content": test_csv,
                "filename": "fastapi_test.csv",
                "user_id": "test_user"
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/files/upload",
                json=upload_data
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ File upload working")
                print(f"   File ID: {data.get('file_id')}")
                print(f"   Filename: {data.get('filename')}")
                print(f"   Execution time: {data.get('execution_time'):.3f}s")
                return True, data.get('file_id')
            else:
                print(f"❌ File upload failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False, None
        except Exception as e:
            print(f"❌ File upload error: {e}")
            return False, None
    
    async def test_file_list(self):
        """测试文件列表"""
        print("\n📋 Testing file list...")
        try:
            response = await self.client.get(f"{self.base_url}/api/files/list")
            if response.status_code == 200:
                data = response.json()
                print("✅ File list working")
                print(f"   Total files: {data.get('total_count')}")
                files = data.get('files', [])
                for file_info in files[:3]:  # 显示前3个文件
                    print(f"   - {file_info.get('filename')} ({file_info.get('file_id')[:8]}...)")
                return True
            else:
                print(f"❌ File list failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ File list error: {e}")
            return False
    
    async def test_intelligent_analysis(self, file_id: str):
        """测试智能分析"""
        print("\n🧠 Testing intelligent analysis...")
        try:
            analysis_data = {
                "file_id": file_id,
                "question": "Analyze the environmental data patterns and trends",
                "include_visualization": True,
                "user_id": "test_user"
            }
            
            response = await self.client.post(
                f"{self.base_url}/api/analysis/intelligent",
                json=analysis_data
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Intelligent analysis working")
                print(f"   Request ID: {data.get('request_id')}")
                print(f"   Insights: {len(data.get('analysis', {}).get('insights', []))}")
                print(f"   Visualization: {data.get('visualization', {}).get('chart_type')}")
                print(f"   Total execution time: {data.get('total_execution_time'):.3f}s")
                
                # 显示洞察
                insights = data.get('analysis', {}).get('insights', [])
                for i, insight in enumerate(insights[:2], 1):
                    print(f"   {i}. {insight.get('title')}: {insight.get('insight')[:80]}...")
                
                return True, data.get('visualization', {}).get('chart_path')
            else:
                print(f"❌ Intelligent analysis failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False, None
        except Exception as e:
            print(f"❌ Intelligent analysis error: {e}")
            return False, None
    
    async def test_chat_completions(self, file_id: str):
        """测试OpenAI兼容的聊天接口"""
        print("\n💬 Testing chat completions...")
        try:
            chat_data = {
                "messages": [
                    {"role": "user", "content": "What insights can you provide about temperature patterns in my data?"}
                ],
                "file_id": file_id,
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            response = await self.client.post(
                f"{self.base_url}/v1/chat/completions",
                json=chat_data
            )
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Chat completions working")
                print(f"   Chat ID: {data.get('id')}")
                print(f"   Model: {data.get('model')}")
                print(f"   Usage: {data.get('usage')}")
                
                assistant_message = data.get('choices', [{}])[0].get('message', {}).get('content', '')
                print(f"   Response: {assistant_message[:150]}...")
                
                return True
            else:
                print(f"❌ Chat completions failed: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
        except Exception as e:
            print(f"❌ Chat completions error: {e}")
            return False
    
    async def test_chart_retrieval(self, chart_path: str):
        """测试图表检索"""
        if not chart_path:
            print("\n📈 Skipping chart retrieval (no chart path)")
            return True
            
        print("\n📈 Testing chart retrieval...")
        try:
            # 提取文件名
            chart_filename = chart_path.split('/')[-1]
            
            response = await self.client.get(f"{self.base_url}/api/charts/{chart_filename}")
            
            if response.status_code == 200:
                print("✅ Chart retrieval working")
                print(f"   Chart size: {len(response.content)} bytes")
                print(f"   Content type: {response.headers.get('content-type')}")
                return True
            else:
                print(f"❌ Chart retrieval failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Chart retrieval error: {e}")
            return False
    
    async def test_agents_list(self):
        """测试智能体列表"""
        print("\n🤖 Testing agents list...")
        try:
            response = await self.client.get(f"{self.base_url}/system/agents")
            if response.status_code == 200:
                data = response.json()
                print("✅ Agents list working")
                print(f"   Total agents: {data.get('total_agents')}")
                print(f"   Ready agents: {data.get('ready_agents')}")
                
                for agent in data.get('agents', []):
                    status = "✅" if agent.get('initialized') else "❌"
                    print(f"   {status} {agent.get('name')}: {len(agent.get('capabilities', []))} capabilities")
                
                return True
            else:
                print(f"❌ Agents list failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Agents list error: {e}")
            return False
    
    async def run_full_test_suite(self):
        """运行完整测试套件"""
        print("🚀 Starting FastAPI Multi-Agent System Test Suite")
        print("=" * 60)
        
        test_results = []
        
        # 基础端点测试
        test_results.append(await self.test_root_endpoint())
        test_results.append(await self.test_health_check())
        
        # 系统状态测试
        status_success, status_data = await self.test_system_status()
        test_results.append(status_success)
        
        # 智能体列表测试
        test_results.append(await self.test_agents_list())
        
        # 文件操作测试
        upload_success, file_id = await self.test_file_upload()
        test_results.append(upload_success)
        
        test_results.append(await self.test_file_list())
        
        # 智能分析测试
        chart_path = None
        if file_id:
            analysis_success, chart_path = await self.test_intelligent_analysis(file_id)
            test_results.append(analysis_success)
            
            # 对话测试
            test_results.append(await self.test_chat_completions(file_id))
        
        # 图表检索测试
        if chart_path:
            test_results.append(await self.test_chart_retrieval(chart_path))
        
        # 测试总结
        print("\n" + "=" * 60)
        print("📊 Test Results Summary")
        print("=" * 60)
        
        passed = sum(test_results)
        total = len(test_results)
        success_rate = (passed / total) * 100 if total > 0 else 0
        
        print(f"✅ Passed: {passed}/{total} tests ({success_rate:.1f}%)")
        
        if success_rate >= 80:
            print("🎉 FastAPI Multi-Agent System is working excellently!")
        elif success_rate >= 60:
            print("⚠️ FastAPI Multi-Agent System is working with some issues")
        else:
            print("❌ FastAPI Multi-Agent System has significant issues")
        
        await self.client.aclose()
        return success_rate


async def main():
    """主测试函数"""
    print("Starting FastAPI application test...")
    print("Make sure the FastAPI server is running on localhost:8001")
    print("To start the server, run: python -m app.main")
    print()
    
    tester = FastAPITester()
    success_rate = await tester.run_full_test_suite()
    
    if success_rate >= 80:
        print("\n🚀 System ready for production use!")
    else:
        print("\n🔧 System needs further debugging before production use.")


if __name__ == "__main__":
    asyncio.run(main())