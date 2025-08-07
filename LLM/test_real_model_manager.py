#!/usr/bin/env python3
"""
测试真实ModelManager的功能
验证Ollama集成和降级机制
"""

import asyncio
import logging
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.services.model_manager import ModelManager
from app.config import settings

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_model_manager():
    """测试ModelManager各项功能"""
    logger.info("🧪 开始测试真实ModelManager...")
    
    # 初始化ModelManager
    model_manager = ModelManager()
    
    # 测试1: 检查Ollama连接
    logger.info("\n📡 测试1: 检查Ollama连接")
    connection_ok = await model_manager.check_ollama_connection()
    logger.info(f"Ollama连接状态: {'✅ 成功' if connection_ok else '❌ 失败 (将使用Mock模式)'}")
    
    # 测试2: 列出可用模型
    logger.info("\n📋 测试2: 列出可用模型")
    models = await model_manager.list_available_models()
    logger.info(f"找到 {len(models)} 个模型:")
    for model in models:
        logger.info(f"  - {model['name']} ({model['size']})")
    
    # 测试3: 获取模型信息
    logger.info("\n🔍 测试3: 获取当前模型信息")
    model_info = await model_manager.get_model_info()
    logger.info(f"当前模型信息: {model_info}")
    
    # 测试4: 加载默认模型
    logger.info("\n⚡ 测试4: 加载默认模型")
    load_success = await model_manager.load_default_model()
    logger.info(f"模型加载: {'✅ 成功' if load_success else '❌ 失败'}")
    
    # 测试5: 文本补全
    logger.info("\n✍️ 测试5: 文本补全")
    test_prompt = "Please briefly introduce the importance of Indoor Air Quality (IAQ)."
    response = await model_manager.generate_completion(test_prompt, max_tokens=200)
    logger.info(f"补全响应: {response[:100]}...")
    
    # 测试6: 聊天补全
    logger.info("\n💬  测试6: 聊天补全")
    test_messages = [
        {"role": "system", "content": "You are a professional IAQ (Indoor Air Quality) analyst."},
        {"role": "user", "content": "What does it mean when CO2 concentration exceeds 1000ppm?"}
    ]
    chat_response = await model_manager.generate_chat_completion(test_messages, max_tokens=150)
    logger.info(f"聊天响应: {chat_response[:100]}...")
    
    # 测试7: 流式补全
    logger.info("\n🌊 测试7: 流式文本补全")
    stream_prompt = "Describe the impact of temperature on indoor comfort:"
    logger.info("流式响应: ", end="")
    token_count = 0
    async for chunk in model_manager.generate_streaming_completion(stream_prompt, max_tokens=100):
        print(chunk, end="", flush=True)
        token_count += 1
        if token_count > 20:  # 限制输出长度
            break
    print()
    
    # 测试8: 流式聊天
    logger.info("\n💭 测试8: 流式聊天补全")
    stream_messages = [
        {"role": "user", "content": "What are the hazards of high humidity?"}
    ]
    logger.info("流式聊天响应: ", end="")
    token_count = 0
    async for chunk in model_manager.generate_streaming_chat(stream_messages, max_tokens=80):
        print(chunk, end="", flush=True)
        token_count += 1
        if token_count > 15:  # 限制输出长度
            break
    print()
    
    # 清理
    await model_manager.cleanup()
    logger.info("\n🧹 测试完成，资源已清理")

async def test_configuration():
    """测试配置参数"""
    logger.info("\n⚙️ 测试配置参数:")
    logger.info(f"模型名称: {settings.model_name}")
    logger.info(f"Ollama主机: {settings.ollama_host}")
    logger.info(f"最大令牌数: {settings.max_tokens}")
    logger.info(f"温度: {settings.temperature}")
    logger.info(f"Top-P: {settings.top_p}")
    logger.info(f"Redis启用: {settings.redis_enabled}")
    logger.info(f"Redis主机: {settings.redis_host}:{settings.redis_port}")

async def main():
    """主测试函数"""
    logger.info("🚀 开始真实LLM集成测试")
    
    try:
        await test_configuration()
        await test_model_manager()
        logger.info("\n🎉 所有测试完成!")
        
    except Exception as e:
        logger.error(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())