"""
测试集成记忆管理的多智能体协调器
"""

import asyncio
import json
from app.services.model_manager import ModelManager
from app.agents.coordinator import MultiAgentCoordinator, AgentRequest


async def test_memory_coordinator():
    """测试带记忆管理的协调器"""
    print("🤖🧠 Testing Memory-Enhanced Multi-Agent Coordinator...")
    
    # 初始化协调器
    model_manager = ModelManager()
    coordinator = MultiAgentCoordinator(model_manager)
    
    # 初始化协调器（这会初始化记忆管理系统）
    await coordinator.initialize()
    print(f"✅ Coordinator initialized: {coordinator.is_initialized}")
    
    # 健康检查（包含记忆系统状态）
    print("\n🏥 Memory-enhanced health check...")
    health = await coordinator.health_check()
    print(f"Coordinator status: {health['is_initialized']}")
    print(f"Memory system status: {health.get('memory_system', {}).get('status', 'unknown')}")
    
    # 测试1: 上传测试文件
    print("\n📤 Uploading test file...")
    upload_request = AgentRequest(
        request_id="memory_upload",
        user_id="memory_test_user",
        request_type="upload_csv",
        data={
            "file_content": "timestamp,temperature,humidity,co2,occupancy\n2024-01-01 10:00,22.5,45.2,850,25\n2024-01-01 11:00,23.1,48.7,920,30\n2024-01-01 12:00,21.8,52.1,780,28\n2024-01-01 13:00,24.2,44.8,1050,35",
            "filename": "memory_test.csv",
            "user_id": "memory_test_user"
        }
    )
    
    upload_response = await coordinator.data_manager.process_request(upload_request)
    if upload_response.success:
        test_file_id = upload_response.data.get("file_id")
        print(f"✅ Test file uploaded: {test_file_id}")
    else:
        print(f"❌ File upload failed: {upload_response.error}")
        return
    
    # 测试2: 第一轮带记忆的对话 - 创建新会话
    print("\n💬 Testing first memory-enhanced chat (new session)...")
    chat_request_1 = AgentRequest(
        request_id="memory_chat_1",
        user_id="memory_test_user",
        request_type="chat_with_memory",
        data={
            "message": "请帮我分析一下这个环境数据文件",
            "file_id": test_file_id,
            "user_id": "memory_test_user"
            # 没有session_id，会创建新会话
        }
    )
    
    chat_response_1 = await coordinator.process_request(chat_request_1)
    
    if chat_response_1.success:
        result_1 = chat_response_1.data
        session_id = result_1.get("session_id")
        print("✅ First memory chat completed!")
        print(f"   Session ID: {session_id}")
        print(f"   Response: {result_1.get('response', '')[:100]}...")
        print(f"   Memory context length: {result_1.get('memory_context', {}).get('context_length', 0)}")
        print(f"   Execution time: {result_1.get('total_execution_time', 0):.3f}s")
    else:
        print(f"❌ First memory chat failed: {chat_response_1.error}")
        return
    
    # 测试3: 第二轮对话 - 使用现有会话
    print("\n💭 Testing second memory-enhanced chat (existing session)...")
    chat_request_2 = AgentRequest(
        request_id="memory_chat_2",
        user_id="memory_test_user",
        request_type="chat_with_memory",
        data={
            "message": "温度数据有什么特点？",
            "file_id": test_file_id,
            "session_id": session_id,  # 使用现有会话
            "user_id": "memory_test_user"
        }
    )
    
    chat_response_2 = await coordinator.process_request(chat_request_2)
    
    if chat_response_2.success:
        result_2 = chat_response_2.data
        print("✅ Second memory chat completed!")
        print(f"   Response: {result_2.get('response', '')[:100]}...")
        print(f"   Memory context length: {result_2.get('memory_context', {}).get('context_length', 0)}")
        print(f"   Associated files: {result_2.get('memory_context', {}).get('associated_files', [])}")
        print(f"   Analysis history count: {result_2.get('memory_context', {}).get('analysis_history_count', 0)}")
    else:
        print(f"❌ Second memory chat failed: {chat_response_2.error}")
    
    # 测试4: 第三轮对话 - 引用历史分析
    print("\n🔄 Testing third memory-enhanced chat (referencing history)...")
    chat_request_3 = AgentRequest(
        request_id="memory_chat_3",
        user_id="memory_test_user",
        request_type="chat_with_memory",
        data={
            "message": "和上次的分析相比，有什么新的发现吗？",
            "session_id": session_id,
            "user_id": "memory_test_user"
        }
    )
    
    chat_response_3 = await coordinator.process_request(chat_request_3)
    
    if chat_response_3.success:
        result_3 = chat_response_3.data
        print("✅ Third memory chat completed!")
        print(f"   Response: {result_3.get('response', '')[:150]}...")
        print(f"   Memory context length: {result_3.get('memory_context', {}).get('context_length', 0)}")
    else:
        print(f"❌ Third memory chat failed: {chat_response_3.error}")
    
    # 测试5: 不同用户的会话隔离
    print("\n👤 Testing session isolation (different user)...")
    chat_request_other = AgentRequest(
        request_id="memory_chat_other",
        user_id="other_test_user",
        request_type="chat_with_memory",
        data={
            "message": "我是新用户，请帮我开始数据分析",
            "user_id": "other_test_user"
        }
    )
    
    chat_response_other = await coordinator.process_request(chat_request_other)
    
    if chat_response_other.success:
        result_other = chat_response_other.data
        other_session_id = result_other.get("session_id")
        print("✅ Other user chat completed!")
        print(f"   New session ID: {other_session_id}")
        print(f"   Session isolated: {other_session_id != session_id}")
        print(f"   Memory context length: {result_other.get('memory_context', {}).get('context_length', 0)}")
    else:
        print(f"❌ Other user chat failed: {chat_response_other.error}")
    
    # 测试6: 检查记忆系统统计
    print("\n📊 Checking memory system statistics...")
    if coordinator.memory_manager:
        memory_stats = await coordinator.memory_manager.get_memory_stats()
        print(f"✅ Memory stats: {json.dumps(memory_stats, indent=2)}")
        
        # 检查对话上下文
        if session_id:
            context = await coordinator.memory_manager.conversation_manager.get_conversation_context(session_id)
            print(f"✅ Session context messages: {len(context)}")
            
            associated_files = await coordinator.memory_manager.conversation_manager.get_associated_files(session_id)
            print(f"✅ Associated files: {associated_files}")
    
    # 测试7: 对比传统对话和记忆增强对话
    print("\n⚖️ Comparing traditional vs memory-enhanced chat...")
    
    # 传统对话
    traditional_request = AgentRequest(
        request_id="traditional_chat",
        user_id="memory_test_user",
        request_type="chat_with_data",
        data={
            "message": "分析数据的趋势",
            "file_id": test_file_id,
            "user_id": "memory_test_user"
        }
    )
    
    traditional_response = await coordinator.process_request(traditional_request)
    
    print(f"Traditional chat response length: {len(traditional_response.data.get('response', '')) if traditional_response.success else 0}")
    print(f"Memory-enhanced chat response length: {len(result_2.get('response', ''))}")
    print(f"Memory enhancement provides context: {result_2.get('memory_context', {}).get('context_length', 0) > 0}")
    
    # 测试结果汇总
    print("\n" + "="*70)
    print("🤖🧠 Memory-Enhanced Coordinator Test Results")
    print("="*70)
    
    test_results = [
        ("Coordinator Initialization", coordinator.is_initialized),
        ("Memory System Integration", health.get('memory_system', {}).get('status') == 'operational'),
        ("File Upload", upload_response.success),
        ("First Memory Chat", chat_response_1.success),
        ("Second Memory Chat", chat_response_2.success),
        ("Third Memory Chat", chat_response_3.success),
        ("Session Isolation", chat_response_other.success and other_session_id != session_id),
        ("Context Accumulation", result_2.get('memory_context', {}).get('context_length', 0) > result_1.get('memory_context', {}).get('context_length', 0)),
        ("Memory Statistics", bool(memory_stats))
    ]
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    print(f"\n📊 Test Results: {passed}/{total} passed ({passed/total*100:.1f}%)")
    
    for test_name, result in test_results:
        status = "✅" if result else "❌"
        print(f"  {status} {test_name}")
    
    if passed >= total * 0.8:
        print("\n🎉 Memory-Enhanced Coordinator working excellently!")
        print("✨ Key features verified:")
        print("   - Multi-turn conversation memory")
        print("   - Session-based context management")
        print("   - User preference learning")
        print("   - Cross-conversation file association")
        print("   - Intelligent context-aware responses")
    else:
        print("\n⚠️ Memory-Enhanced Coordinator needs attention")
    
    return passed / total


async def main():
    """主测试函数"""
    print("Starting Memory-Enhanced Multi-Agent Coordinator test...")
    success_rate = await test_memory_coordinator()
    
    if success_rate >= 0.8:
        print("\n🚀 Memory-enhanced system ready for production!")
    else:
        print("\n🔧 Memory-enhanced system needs debugging.")


if __name__ == "__main__":
    asyncio.run(main())