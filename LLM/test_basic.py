"""
基础测试脚本 - 验证核心组件是否工作
"""

import asyncio
import sys
import os

# 添加项目路径到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_basic_components():
    """测试基础组件"""
    print("🔧 Testing basic components...")
    
    try:
        # 测试model_manager
        print("  Testing ModelManager...")
        from app.services.model_manager import ModelManager
        
        manager = ModelManager()
        connection_status = await manager.check_ollama_connection()
        models = await manager.list_available_models()
        
        print(f"    ✅ ModelManager: connection={connection_status}, models={len(models)}")
        
        # 测试insight_engine
        print("  Testing InsightEngine...")
        from app.services.insight_engine import InsightEngine
        
        engine = InsightEngine()
        test_data = {
            "temperature": [22.0, 23.5, 24.1, 25.0],
            "co2": [450, 600, 750, 900],
            "humidity": [45, 50, 55, 60],
            "occupancy": [10, 15, 20, 25]
        }
        
        insights = await engine.generate_deep_insights(test_data)
        print(f"    ✅ InsightEngine: generated {len(insights)} insights")
        
        for insight in insights:
            print(f"      - {insight.title}: {insight.confidence_score:.2f}")
        
        print("🎉 All basic components working!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_basic_components())
    sys.exit(0 if success else 1)