"""
测试VisualizationAgent可视化智能体
"""

import asyncio
import json
from app.services.model_manager import ModelManager
from app.agents.visualizer import VisualizationAgent, AgentRequest


async def test_visualization_agent():
    """测试可视化智能体"""
    print("📊 Testing Visualization Agent...")
    
    # 初始化
    model_manager = ModelManager()
    visualizer = VisualizationAgent(model_manager)
    
    # 初始化智能体
    await visualizer.initialize()
    print(f"✅ Agent initialized: {visualizer.is_initialized}")
    print(f"📈 Supported chart types: {len(visualizer.supported_chart_types)}")
    
    # 测试数据 (环境数据)
    test_data = {
        "data_content": {
            "temperature": [22.5, 23.1, 21.8, 24.2, 22.9, 23.7, 21.5, 25.1],
            "humidity": [45.2, 48.7, 52.1, 44.8, 46.3, 49.1, 51.2, 43.5],
            "co2": [850, 920, 780, 1050, 890, 940, 820, 1100],
            "occupancy": [25, 30, 28, 35, 27, 32, 26, 38]
        },
        "metadata": {
            "source": "environmental_sensors",
            "time_range": "2024-01-01 to 2024-01-08"
        }
    }
    
    # 测试1: 数据特征分析
    print("\n🔍 Testing data analysis...")
    analysis_request = AgentRequest(
        request_id="test_001",
        user_id="test_user", 
        request_type="create_visualization",
        data=test_data
    )
    
    response = await visualizer.process_request(analysis_request)
    
    if response.success:
        print("✅ Visualization creation completed!")
        print(f"⏱️ Execution time: {response.execution_time:.2f}s")
        
        result = response.data
        print(f"📊 Data analysis: {result['data_analysis']['numeric_count']} numeric variables")
        print(f"🎯 Selected chart: {result['selected_chart']}")
        print(f"📈 Chart suggestions: {', '.join(result['chart_suggestions'])}")
        print(f"🖼️ Chart saved to: {result['visualization']['chart_path']}")
        print(f"📝 Description: {result['visualization']['description']}")
    else:
        print(f"❌ Visualization failed: {response.error}")
    
    # 测试2: 图表类型建议
    print("\n💡 Testing chart type suggestions...")
    suggest_request = AgentRequest(
        request_id="test_002",
        user_id="test_user",
        request_type="suggest_chart_types", 
        data={
            "numeric_count": 4,
            "temporal": True,
            "correlation_potential": True,
            "variables": ["temperature", "humidity", "co2", "occupancy"]
        }
    )
    
    suggest_response = await visualizer.process_request(suggest_request)
    if suggest_response.success:
        print("✅ Chart suggestions generated!")
        suggestions = suggest_response.data
        print(f"Suggested charts: {', '.join(suggestions)}")
    else:
        print(f"❌ Suggestions failed: {suggest_response.error}")
    
    # 测试3: 代码生成
    print("\n💻 Testing code generation...")
    code_request = AgentRequest(
        request_id="test_003",
        user_id="test_user",
        request_type="generate_chart_code",
        data={
            "chart_type": "correlation_matrix",
            "data_content": test_data["data_content"]
        }
    )
    
    code_response = await visualizer.process_request(code_request)
    if code_response.success:
        print("✅ Code generation completed!")
        code_result = code_response.data
        print(f"Chart type: {code_result['chart_type']}")
        print(f"Code length: {len(code_result['code'])} characters")
        print("Generated code preview:")
        print(code_result['code'][:200] + "..." if len(code_result['code']) > 200 else code_result['code'])
    else:
        print(f"❌ Code generation failed: {code_response.error}")
    
    # 测试4: 图表列表
    print("\n📋 Testing chart listing...")
    charts = await visualizer.list_generated_charts()
    print(f"Generated charts: {len(charts)}")
    for chart in charts[:3]:  # 显示前3个
        print(f"  - {chart['filename']} ({chart['size']} bytes)")
    
    # 健康检查
    print("\n🏥 Health check...")
    health = await visualizer.health_check()
    print(f"Agent status: {json.dumps(health, indent=2)}")


if __name__ == "__main__":
    asyncio.run(test_visualization_agent())