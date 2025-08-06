"""
Base Agent Class - 智能体基类
定义所有智能体的通用接口和功能
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime

from app.services.model_manager import ModelManager


@dataclass
class AgentResponse:
    """智能体响应数据结构"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    agent_type: Optional[str] = None
    execution_time: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AgentRequest:
    """智能体请求数据结构"""
    request_id: str
    user_id: str
    request_type: str
    data: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class BaseAgent(ABC):
    """
    智能体基类
    所有智能体都必须继承此类并实现核心方法
    """
    
    def __init__(self, agent_name: str, model_manager: ModelManager):
        self.agent_name = agent_name
        self.model_manager = model_manager
        self.logger = logging.getLogger(f"agent.{agent_name}")
        self.is_initialized = False
        self.capabilities = []
        
    async def initialize(self) -> bool:
        """
        初始化智能体
        子类可以重写此方法进行特定初始化
        """
        try:
            self.logger.info(f"Initializing {self.agent_name} agent...")
            
            # 检查模型管理器状态
            if not hasattr(self.model_manager, 'current_model') or not self.model_manager.current_model:
                self.logger.warning("Model manager not ready, agent may have limited functionality")
                # 尝试加载默认模型
                await self.model_manager.load_default_model()
            
            # 子类特定初始化
            await self._initialize_agent()
            
            self.is_initialized = True
            self.logger.info(f"{self.agent_name} agent initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize {self.agent_name} agent: {e}")
            return False
    
    @abstractmethod
    async def _initialize_agent(self):
        """
        子类特定的初始化逻辑
        必须由子类实现
        """
        pass
    
    @abstractmethod
    async def process_request(self, request: AgentRequest) -> AgentResponse:
        """
        处理智能体请求
        必须由子类实现
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """
        返回智能体能力列表
        必须由子类实现
        """
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """智能体健康检查"""
        return {
            "agent_name": self.agent_name,
            "is_initialized": self.is_initialized,
            "capabilities": self.get_capabilities(),
            "model_loaded": bool(getattr(self.model_manager, 'current_model', None)) if self.model_manager else False,
            "timestamp": datetime.now().isoformat()
        }
    
    async def generate_llm_response(
        self, 
        prompt: str, 
        system_message: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        生成LLM响应的通用方法
        """
        try:
            if not self.model_manager or not getattr(self.model_manager, 'current_model', None):
                self.logger.error("Model manager not available")
                return None
            
            response = await self.model_manager.generate_completion(
                prompt=prompt,
                system_message=system_message,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"LLM generation failed: {e}")
            return None
    
    async def generate_chat_response(
        self,
        messages: List[Dict[str, str]],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7
    ) -> Optional[Dict[str, Any]]:
        """
        生成聊天响应的通用方法
        """
        try:
            if not self.model_manager or not getattr(self.model_manager, 'current_model', None):
                self.logger.error("Model manager not available")
                return None
            
            response = await self.model_manager.generate_chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Chat generation failed: {e}")
            return None
    
    def _create_success_response(
        self, 
        data: Dict[str, Any],
        execution_time: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """创建成功响应"""
        return AgentResponse(
            success=True,
            data=data,
            agent_type=self.agent_name,
            execution_time=execution_time,
            metadata=metadata
        )
    
    def _create_error_response(
        self, 
        error: str,
        execution_time: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """创建错误响应"""
        return AgentResponse(
            success=False,
            error=error,
            agent_type=self.agent_name,
            execution_time=execution_time,
            metadata=metadata
        )
    
    async def _measure_execution_time(self, func, *args, **kwargs):
        """测量执行时间的装饰器方法"""
        start_time = asyncio.get_event_loop().time()
        try:
            result = await func(*args, **kwargs)
            execution_time = asyncio.get_event_loop().time() - start_time
            return result, execution_time
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            raise e
    
    def __str__(self) -> str:
        return f"{self.agent_name}Agent(initialized={self.is_initialized})"
    
    def __repr__(self) -> str:
        return self.__str__()