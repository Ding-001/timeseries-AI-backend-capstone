"""
测试API端点
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_analysis_api():
    """测试分析API"""
    print("🔧 Testing Analysis API...")
    
    try:
        from app.api.analysis import AnalysisRequest, get_insight_engine
        
        engine = get_insight_engine()
        
        # 模拟API请求
        request = AnalysisRequest(data={
            "temperature": [22.0, 23.5, 24.1, 25.0],
            "co2": [450, 600, 750, 900],
            "humidity": [45, 50, 55, 60],
            "occupancy": [10, 15, 20, 25]
        })
        
        print(f"  Request data: {len(request.data)} parameters")
        
        # 直接调用引擎
        insights = await engine.generate_deep_insights(request.data)
        print(f"  ✅ Generated {len(insights)} insights")
        
        for insight in insights:
            print(f"    - {insight.title}: {insight.confidence_score:.2f}")
        
        print("🎉 API components working!")
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_analysis_api())
    sys.exit(0 if success else 1)