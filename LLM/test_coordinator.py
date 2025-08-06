"""
测试Multi-Agent Coordinator多智能体协调器
"""

import asyncio
import json
from app.services.model_manager import ModelManager
from app.agents.coordinator import MultiAgentCoordinator, AgentRequest


async def test_coordinator():
    """测试多智能体协调器"""
    print("🤖 Testing Multi-Agent Coordinator...")
    
    # 初始化
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    
    # 初始化协调器（这会初始化所有子智能体）
    await coordinator.initialize()
    print(f"✅ Coordinator initialized: {coordinator.is_initialized}")
    
    # 健康检查
    print("\n🏥 Health check...")
    health = await coordinator.health_check()
    print(f"Coordinator status: {health['is_initialized']}")
    print(f"Sub-agents status:")
    for agent_name, agent_health in health['sub_agents'].items():
        status = "✅" if agent_health.get('is_initialized', False) else "❌"
        print(f"  - {agent_name}: {status}")
    
    # 首先上传一个测试文件用于协作测试
    print("\n📤 Uploading test file for collaboration...")
    upload_request = AgentRequest(
        request_id="upload_test",
        user_id="test_user",
        request_type="upload_csv",
        data={
            "file_content": "timestamp,temperature,humidity,co2,occupancy\n2024-01-01 10:00,22.5,45.2,850,25\n2024-01-01 11:00,23.1,48.7,920,30\n2024-01-01 12:00,21.8,52.1,780,28",
            "filename": "coordinator_test.csv",
            "user_id": "test_user"
        }
    )
    
    upload_response = await coordinator.data_manager.process_request(upload_request)
    if upload_response.success:
        test_file_id = upload_response.data.get("file_id")
        print(f"✅ Test file uploaded: {test_file_id}")
    else:
        print(f"❌ File upload failed: {upload_response.error}")
        return
    
    # 测试1: 文件分析协作
    print("\n📊 Testing file analysis collaboration...")
    analysis_request = AgentRequest(
        request_id="collab_001",
        user_id="test_user",
        request_type="analyze_file",
        data={
            "file_id": test_file_id,
            "question": "Analyze the environmental data trends",
            "include_visualization": True,
            "user_id": "test_user"
        }
    )
    
    analysis_response = await coordinator.process_request(analysis_request)
    
    if analysis_response.success:
        result = analysis_response.data
        print("✅ File analysis collaboration completed!")
        print(f"⏱️ Total execution time: {result.get('total_execution_time', 0):.2f}s")
        print(f"🤖 Agents involved: {len(result.get('execution_log', []))}")
        
        # 显示执行日志
        for log_entry in result.get('execution_log', []):
            status = "✅" if log_entry['success'] else "❌"
            exec_time = log_entry.get('execution_time') or 0
            print(f"  {status} {log_entry['agent']}: {log_entry['task']} ({exec_time:.2f}s)")
        
        # 显示分析结果
        analysis = result.get('analysis')
        if analysis:
            insights = analysis.get('insights', [])
            print(f"🔍 Generated insights: {len(insights)}")
            for insight in insights[:2]:  # 显示前2个洞察
                print(f"  - {insight['title']}: {insight['insight']}")
        
        # 显示可视化结果
        visualization = result.get('visualization')
        if visualization:
            print(f"📈 Visualization: {visualization['selected_chart']} saved to {visualization['visualization']['chart_path']}")
        
        print(f"📋 Summary: {result.get('summary', 'No summary available')}")
    else:
        print(f"❌ File analysis collaboration failed: {analysis_response.error}")
    
    # 测试2: 对话协作
    print("\n💬 Testing chat collaboration...")
    chat_request = AgentRequest(
        request_id="collab_002",
        user_id="test_user",
        request_type="chat_with_data",
        data={
            "message": "What can you tell me about the temperature patterns?",
            "file_id": test_file_id,
            "user_id": "test_user"
        }
    )
    
    chat_response = await coordinator.process_request(chat_request)
    
    if chat_response.success:
        chat_result = chat_response.data
        print("✅ Chat collaboration completed!")
        print(f"⏱️ Total execution time: {chat_result.get('total_execution_time', 0):.2f}s")
        print(f"💭 User message: {chat_result.get('message')}")
        print(f"🎯 Detected intent: {chat_result.get('intent', {}).get('analysis_type', 'unknown')}")
        print(f"🤖 Response: {chat_result.get('response', 'No response generated')[:200]}...")
    else:
        print(f"❌ Chat collaboration failed: {chat_response.error}")
    
    # 测试3: 协作统计
    print("\n📊 Collaboration statistics...")
    stats = await coordinator.get_collaboration_stats()
    print(f"Total collaborations: {stats['total_collaborations']}")
    print(f"Average execution time: {stats['average_execution_time']:.2f}s")
    print(f"Agents ready: {sum(1 for status in stats['agents_status'].values() if status)}/3")
    
    # 测试4: 通用协作接口
    print("\n🔧 Testing generic collaboration interface...")
    generic_request = AgentRequest(
        request_id="collab_003",
        user_id="test_user", 
        request_type="collaborate",
        data={
            "task_type": "analyze_file",
            "data": {
                "file_id": test_file_id,
                "question": "Provide a comprehensive analysis",
                "include_visualization": True,
                "user_id": "test_user"
            }
        }
    )
    
    generic_response = await coordinator.process_request(generic_request)
    
    if generic_response.success:
        print("✅ Generic collaboration interface working!")
        print(f"⏱️ Execution time: {generic_response.execution_time:.2f}s")
    else:
        print(f"❌ Generic collaboration failed: {generic_response.error}")
    
    print("\n🎉 Multi-Agent Coordinator testing completed!")


if __name__ == "__main__":
    asyncio.run(test_coordinator())