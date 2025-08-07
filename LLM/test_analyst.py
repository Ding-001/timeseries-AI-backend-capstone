"""
测试AnalystAgent分析师智能体
"""

import asyncio
import json
from app.services.model_manager import ModelManager
from app.agents.analyst import AnalystAgent, AgentRequest


async def test_analyst_agent():
    """测试分析师智能体"""
    print("🧠 Testing Analyst Agent...")
    
    # 初始化
    model_manager = ModelManager()
    analyst = AnalystAgent(model_manager)
    
    # 初始化智能体
    await analyst.initialize()
    print(f"✅ Agent initialized: {analyst.is_initialized}")
    
    # 测试数据
    test_data = {
        "question": "Analyze the environmental data trends",
        "data_info": {
            "columns": ["timestamp", "temperature", "humidity", "co2", "occupancy"],
            "row_count": 100
        },
        "data_content": {
            "temperature": [22.5, 23.1, 21.8, 24.2, 22.9],
            "humidity": [45.2, 48.7, 52.1, 44.8, 46.3],
            "co2": [850, 920, 780, 1050, 890],
            "occupancy": [25, 30, 28, 35, 27]
        }
    }
    
    # 创建请求
    request = AgentRequest(
        request_id="test_001",
        user_id="test_user",
        request_type="analyze_data",
        data=test_data
    )
    
    # 处理请求
    print("\n📊 Processing analysis request...")
    response = await analyst.process_request(request)
    
    if response.success:
        print("✅ Analysis completed successfully!")
        print(f"⏱️ Execution time: {response.execution_time:.2f}s")
        print(f"🔍 Insights generated: {len(response.data.get('insights', []))}")
        
        # 打印洞察
        insights = response.data.get('insights', [])
        for i, insight in enumerate(insights, 1):
            print(f"\n{i}. **{insight['title']}**")
            print(f"   {insight['insight']}")
            print(f"   Confidence: {insight['confidence']}")
            print(f"   Recommendations: {', '.join(insight['recommendations'])}")
    else:
        print(f"❌ Analysis failed: {response.error}")
    
    # 测试意图理解
    print("\n🎯 Testing intent clarification...")
    intent_request = AgentRequest(
        request_id="test_002", 
        user_id="test_user",
        request_type="clarify_intent",
        data={
            "question": "Show me temperature correlations with other metrics",
            "data_info": test_data["data_info"]
        }
    )
    
    intent_response = await analyst.process_request(intent_request)
    if intent_response.success:
        print("✅ Intent analysis completed!")
        print(f"Intent: {json.dumps(intent_response.data, indent=2)}")
    else:
        print(f"❌ Intent analysis failed: {intent_response.error}")
    
    # 健康检查
    print("\n🏥 Health check...")
    health = await analyst.health_check()
    print(f"Agent status: {json.dumps(health, indent=2)}")


if __name__ == "__main__":
    asyncio.run(test_analyst_agent())