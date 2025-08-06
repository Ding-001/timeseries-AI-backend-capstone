"""
测试记忆管理系统
"""

import asyncio
import json
from app.services.memory_manager import IntegratedMemoryManager
from app.services.redis_store import RedisStore, RedisMemoryStoreFactory


async def test_memory_manager():
    """测试记忆管理系统"""
    print("🧠 Testing Memory Management System...")
    
    # 首先测试Redis连接
    print("\n🔗 Testing Redis connection...")
    redis_available = await RedisMemoryStoreFactory.test_connection()
    
    if redis_available:
        print("✅ Redis connection successful - using Redis store")
        short_term_store = RedisStore()
        long_term_store = RedisStore(db=1)  # 使用不同的数据库
    else:
        print("⚠️ Redis not available - using in-memory store")
        short_term_store = None  # 将使用默认的InMemoryStore
        long_term_store = None
    
    # 初始化集成记忆管理器
    memory_manager = IntegratedMemoryManager(short_term_store, long_term_store)
    await memory_manager.initialize()
    
    # 测试1: 创建对话会话
    print("\n💬 Testing conversation session creation...")
    user_id = "test_user_001"
    session_id = await memory_manager.start_conversation(
        user_id, 
        initial_context={"domain": "environmental_analysis", "language": "zh-CN"}
    )
    print(f"✅ Created session: {session_id}")
    
    # 测试2: 处理多轮对话
    print("\n🔄 Testing multi-turn conversation...")
    
    # 第一轮对话
    user_msg_1 = "请分析一下我的环境数据"
    context_1 = await memory_manager.process_user_message(
        session_id, user_msg_1, file_id="test_file_001"
    )
    print(f"✅ Processed message 1 - Context length: {context_1.get('context_length')}")
    
    await memory_manager.add_assistant_response(
        session_id, 
        "我会为您分析环境数据。请提供具体的数据文件。",
        analysis_result={"intent": "data_analysis_request", "confidence": 0.9}
    )
    
    # 第二轮对话
    user_msg_2 = "温度数据有什么趋势？"
    context_2 = await memory_manager.process_user_message(
        session_id, user_msg_2, file_id="test_file_001"
    )
    print(f"✅ Processed message 2 - Context length: {context_2.get('context_length')}")
    
    await memory_manager.add_assistant_response(
        session_id,
        "根据您的温度数据分析，发现了以下趋势：温度在21-26°C范围内波动，整体呈稳定趋势。",
        analysis_result={
            "analysis_type": "trend_analysis",
            "insights": ["temperature_stable", "comfortable_range"],
            "chart_generated": "time_series"
        }
    )
    
    # 第三轮对话 - 引用之前的分析
    user_msg_3 = "和上次的湿度分析对比一下"
    context_3 = await memory_manager.process_user_message(
        session_id, user_msg_3, file_id="test_file_002"
    )
    print(f"✅ Processed message 3 - Context length: {context_3.get('context_length')}")
    
    # 测试3: 检查对话上下文
    print("\n📋 Testing conversation context retrieval...")
    final_context = await memory_manager.conversation_manager.get_conversation_context(session_id)
    print(f"✅ Final context contains {len(final_context)} messages")
    
    for i, msg in enumerate(final_context, 1):
        print(f"  {i}. [{msg['role']}] {msg['content'][:50]}...")
    
    # 测试4: 检查关联文件
    print("\n📁 Testing associated files...")
    associated_files = await memory_manager.conversation_manager.get_associated_files(session_id)
    print(f"✅ Associated files: {associated_files}")
    
    # 测试5: 检查分析历史
    print("\n📊 Testing analysis history...")
    analysis_history = await memory_manager.conversation_manager.get_analysis_history(session_id)
    print(f"✅ Analysis history contains {len(analysis_history)} entries")
    
    for i, analysis in enumerate(analysis_history, 1):
        analysis_data = analysis.get('analysis', {})
        print(f"  {i}. {analysis_data.get('analysis_type', 'unknown')} - {len(analysis_data.get('insights', []))} insights")
    
    # 测试6: 用户偏好学习
    print("\n🎯 Testing preference learning...")
    interaction_data = {
        "selected_chart_type": "time_series",
        "analysis_type": "trend_analysis",
        "context": {"domain": "environmental"}
    }
    
    learned = await memory_manager.learn_from_interaction(session_id, interaction_data)
    print(f"✅ Preference learning: {learned}")
    
    # 获取学习到的偏好
    preferences = await memory_manager.preference_manager.get_user_preferences(user_id)
    if preferences:
        print(f"✅ User preferences: {preferences.preferred_chart_types}")
        print(f"✅ Analysis patterns: {list(preferences.analysis_patterns.keys())}")
    
    # 测试7: 记忆统计
    print("\n📈 Testing memory statistics...")
    stats = await memory_manager.get_memory_stats()
    print(f"✅ Memory stats: {json.dumps(stats, indent=2)}")
    
    # 测试8: 会话上下文更新
    print("\n🔄 Testing session context update...")
    context_update = {
        "current_analysis_focus": "temperature_trends",
        "preferred_visualization": "time_series",
        "domain_expertise": "environmental_monitoring"
    }
    
    updated = await memory_manager.conversation_manager.update_session_context(session_id, context_update)
    print(f"✅ Context update: {updated}")
    
    # 测试9: 创建第二个会话测试隔离性
    print("\n🔄 Testing session isolation...")
    session_id_2 = await memory_manager.start_conversation(user_id, {"test": "isolation"})
    
    context_session_1 = await memory_manager.conversation_manager.get_conversation_context(session_id)
    context_session_2 = await memory_manager.conversation_manager.get_conversation_context(session_id_2)
    
    print(f"✅ Session 1 messages: {len(context_session_1)}")
    print(f"✅ Session 2 messages: {len(context_session_2)}")
    print(f"✅ Sessions are isolated: {len(context_session_1) != len(context_session_2)}")
    
    # 测试结果汇总
    print("\n" + "="*60)
    print("🧠 Memory Management System Test Results")
    print("="*60)
    
    test_results = [
        ("Redis Connection", redis_available),
        ("Session Creation", bool(session_id)),
        ("Multi-turn Conversation", len(final_context) >= 5),
        ("Context Management", context_3.get('context_length', 0) > 0),
        ("File Association", len(associated_files) > 0),
        ("Analysis History", len(analysis_history) > 0),
        ("Preference Learning", learned),
        ("Session Isolation", len(context_session_1) != len(context_session_2))
    ]
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    print(f"\n📊 Test Results: {passed}/{total} passed ({passed/total*100:.1f}%)")
    
    for test_name, result in test_results:
        status = "✅" if result else "❌"
        print(f"  {status} {test_name}")
    
    if passed >= total * 0.8:
        print("\n🎉 Memory Management System working excellently!")
    else:
        print("\n⚠️ Memory Management System needs attention")
    
    # 清理测试数据
    print("\n🧹 Cleaning up test data...")
    if redis_available:
        await short_term_store.close()
        if long_term_store:
            await long_term_store.close()
    
    return passed / total


async def main():
    """主测试函数"""
    print("Starting Memory Management System test...")
    success_rate = await test_memory_manager()
    
    if success_rate >= 0.8:
        print("\n🚀 Memory system ready for integration!")
    else:
        print("\n🔧 Memory system needs debugging before integration.")


if __name__ == "__main__":
    asyncio.run(main())