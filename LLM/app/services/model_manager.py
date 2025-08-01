"""
真实LLM模型管理器 - Ollama集成版本
支持DeepSeek R1和其他Ollama模型的完整集成
"""

import asyncio
import logging
import json
from typing import Dict, List, Optional, Any, Union, AsyncGenerator
from ..config import settings

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    logging.warning("Ollama library not available. Install with: pip install ollama")


class ModelManager:
    """真实LLM模型管理器 - Ollama集成版本"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.current_model = settings.model_name
        self.client = None
        self.ollama_available = OLLAMA_AVAILABLE
        
        if self.ollama_available:
            # 初始化Ollama客户端
            try:
                self.client = ollama.AsyncClient(host=settings.ollama_host)
                self.logger.info(f"Ollama client initialized: {settings.ollama_host}")
            except Exception as e:
                self.logger.error(f"Failed to initialize Ollama client: {e}")
                self.ollama_available = False
        else:
            self.logger.warning("Ollama not available, falling back to mock responses")
        
    async def check_ollama_connection(self) -> bool:
        """检查Ollama连接"""
        if not self.ollama_available or not self.client:
            return False
            
        try:
            # 尝试列出模型来检查连接
            models = await self.client.list()
            self.logger.info(f"Ollama connection successful. Found {len(models.get('models', []))} models")
            return True
        except Exception as e:
            self.logger.error(f"Ollama connection failed: {e}")
            return False
    
    async def list_available_models(self) -> List[Dict[str, Any]]:
        """列出可用模型"""
        if not self.ollama_available or not self.client:
            # 返回模拟模型列表
            return [
                {"name": "deepseek-r1-distill-qwen-7b", "size": "4.5GB"},
                {"name": "llama2", "size": "3.8GB"}
            ]
            
        try:
            response = await self.client.list()
            models = []
            for model in response.get('models', []):
                models.append({
                    "name": model.get('name', ''),
                    "size": self._format_size(model.get('size', 0)),
                    "modified_at": model.get('modified_at', ''),
                    "digest": model.get('digest', '')
                })
            return models
        except Exception as e:
            self.logger.error(f"Failed to list models: {e}")
            return []
    
    async def load_default_model(self) -> bool:
        """加载默认模型"""
        if not self.ollama_available or not self.client:
            self.logger.warning("Ollama not available, using mock model")
            return True
            
        try:
            # 检查模型是否已经下载
            models = await self.list_available_models()
            model_names = [m['name'] for m in models]
            
            if self.current_model not in model_names:
                self.logger.info(f"Model {self.current_model} not found, pulling...")
                # 拉取模型
                await self.client.pull(self.current_model)
                self.logger.info(f"Model {self.current_model} pulled successfully")
            
            # 预加载模型（发送空请求来预热）
            await self.client.generate(
                model=self.current_model, 
                prompt="Hello", 
                options={"num_predict": 1}
            )
            
            self.logger.info(f"Default model loaded: {self.current_model}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load default model: {e}")
            return False
    
    async def generate_completion(self, prompt: str, **kwargs) -> str:
        """生成文本补全"""
        if not self.ollama_available or not self.client:
            raise Exception("Ollama not available - please check connection")
            
        try:
            # 合并配置参数
            options = {
                "temperature": kwargs.get("temperature", settings.temperature),
                "top_p": kwargs.get("top_p", settings.top_p),
                "num_predict": kwargs.get("max_tokens", settings.max_tokens),
            }
            
            response = await self.client.generate(
                model=self.current_model,
                prompt=prompt,
                options=options
            )
            
            return response.get('response', '')
        except Exception as e:
            self.logger.error(f"Generation failed: {e}")
            return f"Error generating response: {str(e)}"
    
    async def generate_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """生成聊天补全"""
        if not self.ollama_available or not self.client:
            raise Exception("Ollama not available - please check connection")
            
        try:
            # 合并配置参数
            options = {
                "temperature": kwargs.get("temperature", settings.temperature),
                "top_p": kwargs.get("top_p", settings.top_p),
                "num_predict": kwargs.get("max_tokens", settings.max_tokens),
            }
            
            response = await self.client.chat(
                model=self.current_model,
                messages=messages,
                options=options
            )
            
            return response.get('message', {}).get('content', '')
        except Exception as e:
            self.logger.error(f"Chat completion failed: {e}")
            return f"Error generating chat response: {str(e)}"
    
    async def generate_streaming_completion(self, prompt: str, **kwargs) -> AsyncGenerator[str, None]:
        """生成流式文本补全"""
        if not self.ollama_available or not self.client:
            raise Exception("Ollama not available - please check connection")
            
        try:
            options = {
                "temperature": kwargs.get("temperature", settings.temperature),
                "top_p": kwargs.get("top_p", settings.top_p),
                "num_predict": kwargs.get("max_tokens", settings.max_tokens),
            }
            
            async for chunk in await self.client.generate(
                model=self.current_model,
                prompt=prompt,
                options=options,
                stream=True
            ):
                if chunk.get('response'):
                    yield chunk['response']
        except Exception as e:
            self.logger.error(f"Streaming generation failed: {e}")
            yield f"Error in streaming: {str(e)}"
    
    async def generate_streaming_chat(self, messages: List[Dict[str, str]], **kwargs) -> AsyncGenerator[str, None]:
        """生成流式聊天补全"""
        if not self.ollama_available or not self.client:
            raise Exception("Ollama not available - please check connection")
            
        try:
            options = {
                "temperature": kwargs.get("temperature", settings.temperature),
                "top_p": kwargs.get("top_p", settings.top_p),
                "num_predict": kwargs.get("max_tokens", settings.max_tokens),
            }
            
            async for chunk in await self.client.chat(
                model=self.current_model,
                messages=messages,
                options=options,
                stream=True
            ):
                if chunk.get('message', {}).get('content'):
                    yield chunk['message']['content']
        except Exception as e:
            self.logger.error(f"Streaming chat failed: {e}")
            yield f"Error in streaming chat: {str(e)}"
    
    def _format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes == 0:
            return "0B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s}{size_names[i]}"
    
    async def get_model_info(self) -> Dict[str, Any]:
        """获取当前模型信息"""
        if not self.ollama_available or not self.client:
            return {
                "name": self.current_model,
                "status": "error", 
                "available": False,
                "error": "Ollama not available"
            }
            
        try:
            models = await self.list_available_models()
            current_model_info = next(
                (m for m in models if m['name'] == self.current_model), 
                None
            )
            
            return {
                "name": self.current_model,
                "status": "loaded" if current_model_info else "not_found",
                "available": self.ollama_available,
                "size": current_model_info.get('size', 'unknown') if current_model_info else 'unknown',
                "ollama_host": settings.ollama_host
            }
        except Exception as e:
            self.logger.error(f"Failed to get model info: {e}")
            return {
                "name": self.current_model,
                "status": "error",
                "available": False,
                "error": str(e)
            }
    
    async def cleanup(self):
        """清理资源"""
        if self.client:
            # Ollama客户端通常不需要显式清理
            pass
        self.logger.info("Model manager cleanup completed")