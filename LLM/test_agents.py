"""
测试智能体系统
验证基础功能是否正常工作
"""

import asyncio
import logging
from app.services.model_manager import ModelManager
from app.agents.data_manager import DataManagerAgent
from app.agents.base_agent import AgentRequest

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_data_manager():
    """测试数据管理智能体"""
    logger.info("🧪 Testing Data Manager Agent...")
    
    try:
        # 初始化模型管理器（不需要真正的Ollama连接）
        model_manager = ModelManager()
        
        # 初始化数据管理智能体
        data_agent = DataManagerAgent(model_manager, "storage")
        
        # 初始化智能体
        init_success = await data_agent.initialize()
        logger.info(f"Agent initialization: {'✅ Success' if init_success else '❌ Failed'}")
        
        # 健康检查
        health = await data_agent.health_check()
        logger.info(f"Health check: {health}")
        
        # 测试CSV上传模拟
        csv_content = """timestamp,temperature,humidity,co2
2024-01-01 10:00:00,22.5,45.2,400
2024-01-01 11:00:00,23.1,47.8,450
2024-01-01 12:00:00,24.2,49.1,520"""
        
        request = AgentRequest(
            request_id="test-001",
            user_id="test-user",
            request_type="upload_csv",
            data={
                "file_content": csv_content,
                "filename": "test_data.csv",
                "user_id": "test-user"
            }
        )
        
        response = await data_agent.process_request(request)
        logger.info(f"CSV upload test: {'✅ Success' if response.success else '❌ Failed'}")
        if response.success:
            logger.info(f"File ID: {response.data.get('file_id')}")
            logger.info(f"Summary: {response.data.get('summary', {}).get('basic_info')}")
        else:
            logger.error(f"Error: {response.error}")
        
        return response.success
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        return False

async def main():
    """主测试函数"""
    logger.info("🚀 Starting Agent System Tests...")
    
    # 测试数据管理智能体
    data_manager_ok = await test_data_manager()
    
    # 汇总结果
    logger.info("📊 Test Results Summary:")
    logger.info(f"  Data Manager Agent: {'✅ PASS' if data_manager_ok else '❌ FAIL'}")
    
    if data_manager_ok:
        logger.info("🎉 All tests passed! Agent system is ready.")
    else:
        logger.error("💥 Some tests failed. Please check the logs.")

if __name__ == "__main__":
    asyncio.run(main())