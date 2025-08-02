#!/usr/bin/env python3
"""
专门测试ModelManager集成的功能
验证真实LLM集成与现有智能体系统的兼容性
"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.services.model_manager import ModelManager
from app.agents.base_agent import BaseAgent, AgentRequest
from app.agents.data_manager import DataManagerAgent
from app.agents.analyst import AnalystAgent
from app.config import settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TestModelManagerIntegration:
    """测试ModelManager与智能体系统集成"""
    
    def __init__(self):
        self.model_manager = None
        self.agents = {}
    
    async def setup(self):
        """初始化测试环境"""
        logger.info("🔧 初始化测试环境...")
        
        # 初始化ModelManager
        self.model_manager = ModelManager()
        
        # 初始化智能体（使用真实ModelManager）
        self.agents['data_manager'] = DataManagerAgent(self.model_manager)
        self.agents['analyst'] = AnalystAgent(self.model_manager)
        
        logger.info("✅ 测试环境初始化完成")
    
    async def test_model_manager_basic(self):
        """测试ModelManager基础功能"""
        logger.info("\n📡 测试ModelManager基础功能...")
        
        # 连接测试
        connected = await self.model_manager.check_ollama_connection()
        logger.info(f"Ollama连接: {'✅ 连接成功' if connected else '⚠️ 使用Mock模式'}")
        
        # 模型信息
        model_info = await self.model_manager.get_model_info()
        logger.info(f"当前模型: {model_info['name']} ({model_info['status']})")
        
        # 加载模型
        loaded = await self.model_manager.load_default_model()
        logger.info(f"模型加载: {'✅ 成功' if loaded else '❌ 失败'}")
        
        return connected or model_info['status'] == 'mock'
    
    async def test_text_generation(self):
        """测试文本生成功能"""
        logger.info("\n✍️ 测试文本生成...")
        
        # 基础文本补全
        prompt = "Key indicators for Indoor Air Quality (IAQ) monitoring include:"
        response = await self.model_manager.generate_completion(
            prompt, 
            max_tokens=100, 
            temperature=0.3
        )
        
        logger.info(f"文本补全响应 ({len(response)} 字符): {response[:80]}...")
        
        # 聊天补全
        messages = [
            {"role": "system", "content": "You are a professional IAQ analyst."},
            {"role": "user", "content": "Is CO2 concentration of 1200ppm normal?"}
        ]
        
        chat_response = await self.model_manager.generate_chat_completion(
            messages, 
            max_tokens=80
        )
        
        logger.info(f"聊天补全响应 ({len(chat_response)} 字符): {chat_response[:80]}...")
        
        return len(response) > 0 and len(chat_response) > 0
    
    async def test_streaming_generation(self):
        """测试流式生成"""
        logger.info("\n🌊 测试流式生成...")
        
        prompt = "The impact of temperature on human comfort:"
        logger.info("流式文本: ", end="")
        
        chunks = []
        async for chunk in self.model_manager.generate_streaming_completion(
            prompt, max_tokens=50
        ):
            print(chunk, end="", flush=True)
            chunks.append(chunk)
            if len(chunks) > 10:  # 限制测试长度
                break
        
        print()  # 换行
        
        # 流式聊天
        messages = [{"role": "user", "content": "What is the ideal humidity range?"}]
        logger.info("流式聊天: ", end="")
        
        chat_chunks = []
        async for chunk in self.model_manager.generate_streaming_chat(
            messages, max_tokens=30
        ):
            print(chunk, end="", flush=True)
            chat_chunks.append(chunk)
            if len(chat_chunks) > 8:  # 限制测试长度
                break
        
        print()  # 换行
        
        return len(chunks) > 0 and len(chat_chunks) > 0
    
    async def test_agent_integration(self):
        """测试与智能体系统集成"""
        logger.info("\n🤖 测试智能体集成...")
        
        # 使用已初始化的智能体测试LLM功能
        data_manager = self.agents['data_manager']
        
        # 测试generate_llm_response (从BaseAgent继承)
        llm_response = await data_manager.generate_llm_response(
            "Briefly describe the importance of IAQ monitoring",
            max_tokens=60
        )
        
        logger.info(f"DataManager LLM响应: {llm_response[:80]}...")
        
        # 测试generate_chat_response
        chat_messages = [
            {"role": "user", "content": "What is PM2.5?"}
        ]
        
        chat_response = await data_manager.generate_chat_response(
            chat_messages,
            max_tokens=50
        )
        
        logger.info(f"DataManager聊天响应: {chat_response[:80]}...")
        
        return len(llm_response) > 0 and len(chat_response) > 0
    
    async def test_analyst_agent_integration(self):
        """测试AnalystAgent的LLM集成"""
        logger.info("\n🧠 测试AnalystAgent集成...")
        
        analyst = self.agents['analyst']
        
        # 创建测试请求
        request = AgentRequest(
            request_id="test_req_001",
            user_id="test_user", 
            request_type="intent_clarification",
            data={"message": "Analyze temperature data trends"},
            context={"data_summary": {"temperature": {"mean": 22.5, "std": 2.1}}}
        )
        
        # 测试意图理解
        try:
            response = await analyst.clarify_user_intent(request)
            logger.info(f"意图理解响应: {response.content[:100]}...")
            
            return response.success
        except Exception as e:
            logger.warning(f"AnalystAgent测试遇到问题: {e}")
            return False
    
    async def test_configuration_integration(self):
        """测试配置集成"""
        logger.info("\n⚙️ 测试配置集成...")
        
        config_tests = {
            "模型名称": settings.model_name,
            "Ollama主机": settings.ollama_host,
            "最大令牌数": settings.max_tokens,
            "温度": settings.temperature,
            "Top-P": settings.top_p,
            "Redis启用": settings.redis_enabled,
            "内存启用": settings.memory_enabled,
        }
        
        for key, value in config_tests.items():
            logger.info(f"  {key}: {value}")
        
        return all(value is not None for value in config_tests.values())
    
    async def run_all_tests(self):
        """运行所有测试"""
        logger.info("🚀 开始ModelManager集成测试套件")
        logger.info("=" * 60)
        
        test_results = {}
        
        try:
            await self.setup()
            
            # 运行各项测试
            tests = [
                ("基础功能", self.test_model_manager_basic),
                ("文本生成", self.test_text_generation),
                ("流式生成", self.test_streaming_generation),
                ("智能体集成", self.test_agent_integration),
                ("分析师集成", self.test_analyst_agent_integration),
                ("配置集成", self.test_configuration_integration),
            ]
            
            for test_name, test_func in tests:
                try:
                    result = await test_func()
                    test_results[test_name] = result
                    status = "✅ 通过" if result else "❌ 失败"
                    logger.info(f"\n{test_name}测试: {status}")
                except Exception as e:
                    test_results[test_name] = False
                    logger.error(f"\n{test_name}测试异常: {e}")
            
            # 清理
            await self.model_manager.cleanup()
            
            # 总结
            logger.info("\n" + "=" * 60)
            logger.info("📊 测试结果总结")
            logger.info("=" * 60)
            
            passed = sum(test_results.values())
            total = len(test_results)
            
            for test_name, result in test_results.items():
                status = "✅" if result else "❌"
                logger.info(f"{status} {test_name}: {'通过' if result else '失败'}")
            
            logger.info(f"\n🎯 总体结果: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
            
            if passed == total:
                logger.info("🎉 所有测试通过！ModelManager集成成功！")
            elif passed >= total * 0.8:
                logger.info("⚠️ 大部分测试通过，系统基本可用")
            else:
                logger.info("❌ 多项测试失败，需要进一步调试")
                
        except Exception as e:
            logger.error(f"测试套件执行失败: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """主函数"""
    tester = TestModelManagerIntegration()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())