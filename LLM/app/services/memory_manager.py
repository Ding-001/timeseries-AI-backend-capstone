"""
Memory Manager - 对话记忆管理系统
实现多层次记忆架构：短期记忆(Redis) + 长期记忆(PostgreSQL) + 文件关联记忆
"""

import json
import logging
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import uuid


@dataclass
class ConversationMessage:
    """对话消息数据结构"""
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime
    message_id: str
    file_id: Optional[str] = None
    analysis_result: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ConversationSession:
    """对话会话数据结构"""
    session_id: str
    user_id: str
    created_at: datetime
    last_active: datetime
    messages: List[ConversationMessage]
    context: Dict[str, Any]
    associated_files: List[str]  # 关联的文件ID列表
    analysis_history: List[Dict[str, Any]]  # 分析历史


@dataclass
class UserPreference:
    """用户偏好数据结构"""
    user_id: str
    preferred_chart_types: List[str]
    analysis_patterns: Dict[str, Any]
    frequent_questions: List[str]
    domain_knowledge: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


class BaseMemoryStore(ABC):
    """记忆存储抽象基类"""
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """获取数据"""
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """存储数据"""
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        """删除数据"""
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass


class InMemoryStore(BaseMemoryStore):
    """内存存储实现 (Redis的简化版本，用于测试)"""
    
    def __init__(self):
        self.data = {}
        self.expires = {}
        self.logger = logging.getLogger(__name__)
    
    async def get(self, key: str) -> Optional[Any]:
        """获取数据"""
        try:
            # 检查是否过期
            if key in self.expires:
                if datetime.now() > self.expires[key]:
                    await self.delete(key)
                    return None
            
            return self.data.get(key)
        except Exception as e:
            self.logger.error(f"Failed to get key {key}: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """存储数据"""
        try:
            self.data[key] = value
            
            if ttl:
                self.expires[key] = datetime.now() + timedelta(seconds=ttl)
            elif key in self.expires:
                del self.expires[key]
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to set key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """删除数据"""
        try:
            if key in self.data:
                del self.data[key]
            if key in self.expires:
                del self.expires[key]
            return True
        except Exception as e:
            self.logger.error(f"Failed to delete key {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        return key in self.data and (key not in self.expires or datetime.now() <= self.expires[key])


class ConversationMemoryManager:
    """对话记忆管理器"""
    
    def __init__(self, short_term_store: BaseMemoryStore = None):
        self.short_term_store = short_term_store or InMemoryStore()
        self.logger = logging.getLogger(__name__)
        
        # 记忆配置
        self.short_term_ttl = 7200  # 2小时
        self.max_context_messages = 20  # 最大上下文消息数
        self.max_session_age_days = 7  # 会话最大保存天数
    
    async def create_session(self, user_id: str, initial_context: Optional[Dict[str, Any]] = None) -> str:
        """创建新的对话会话"""
        session_id = str(uuid.uuid4())
        
        session = ConversationSession(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            last_active=datetime.now(),
            messages=[],
            context=initial_context or {},
            associated_files=[],
            analysis_history=[]
        )
        
        await self._save_session(session)
        
        self.logger.info(f"Created new conversation session: {session_id} for user: {user_id}")
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[ConversationSession]:
        """获取对话会话"""
        try:
            session_data = await self.short_term_store.get(f"session:{session_id}")
            if session_data:
                return self._deserialize_session(session_data)
            return None
        except Exception as e:
            self.logger.error(f"Failed to get session {session_id}: {e}")
            return None
    
    async def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str, 
        file_id: Optional[str] = None,
        analysis_result: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加消息到对话会话"""
        try:
            session = await self.get_session(session_id)
            if not session:
                self.logger.warning(f"Session {session_id} not found")
                return False
            
            message = ConversationMessage(
                role=role,
                content=content,
                timestamp=datetime.now(),
                message_id=str(uuid.uuid4()),
                file_id=file_id,
                analysis_result=analysis_result,
                metadata=metadata
            )
            
            session.messages.append(message)
            session.last_active = datetime.now()
            
            # 如果有文件ID，添加到关联文件列表
            if file_id and file_id not in session.associated_files:
                session.associated_files.append(file_id)
            
            # 如果有分析结果，添加到分析历史
            if analysis_result:
                session.analysis_history.append({
                    "timestamp": datetime.now().isoformat(),
                    "message_id": message.message_id,
                    "analysis": analysis_result
                })
            
            # 限制消息数量
            if len(session.messages) > self.max_context_messages:
                session.messages = session.messages[-self.max_context_messages:]
            
            await self._save_session(session)
            
            self.logger.debug(f"Added message to session {session_id}: {role}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add message to session {session_id}: {e}")
            return False
    
    async def get_conversation_context(
        self, 
        session_id: str, 
        max_messages: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取对话上下文"""
        try:
            session = await self.get_session(session_id)
            if not session:
                return []
            
            messages = session.messages
            if max_messages:
                messages = messages[-max_messages:]
            
            context = []
            for msg in messages:
                context.append({
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "file_id": msg.file_id,
                    "has_analysis": bool(msg.analysis_result)
                })
            
            return context
            
        except Exception as e:
            self.logger.error(f"Failed to get conversation context for session {session_id}: {e}")
            return []
    
    async def get_associated_files(self, session_id: str) -> List[str]:
        """获取会话关联的文件ID列表"""
        try:
            session = await self.get_session(session_id)
            if session:
                return session.associated_files
            return []
        except Exception as e:
            self.logger.error(f"Failed to get associated files for session {session_id}: {e}")
            return []
    
    async def get_analysis_history(self, session_id: str) -> List[Dict[str, Any]]:
        """获取分析历史"""
        try:
            session = await self.get_session(session_id)
            if session:
                return session.analysis_history
            return []
        except Exception as e:
            self.logger.error(f"Failed to get analysis history for session {session_id}: {e}")
            return []
    
    async def update_session_context(self, session_id: str, context_update: Dict[str, Any]) -> bool:
        """更新会话上下文"""
        try:
            session = await self.get_session(session_id)
            if not session:
                return False
            
            session.context.update(context_update)
            session.last_active = datetime.now()
            
            await self._save_session(session)
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update session context {session_id}: {e}")
            return False
    
    async def get_recent_sessions(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """获取用户最近的会话列表"""
        # 简化实现：在生产环境中应该从数据库查询
        try:
            # 这里应该实现从长期存储中查询用户的会话列表
            # 暂时返回空列表
            return []
        except Exception as e:
            self.logger.error(f"Failed to get recent sessions for user {user_id}: {e}")
            return []
    
    async def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        try:
            return await self.short_term_store.delete(f"session:{session_id}")
        except Exception as e:
            self.logger.error(f"Failed to delete session {session_id}: {e}")
            return False
    
    async def cleanup_expired_sessions(self) -> int:
        """清理过期会话"""
        # 简化实现：在生产环境中应该扫描所有会话并清理过期的
        cleaned = 0
        self.logger.info(f"Cleaned up {cleaned} expired sessions")
        return cleaned
    
    async def _save_session(self, session: ConversationSession) -> bool:
        """保存会话到短期存储"""
        try:
            session_data = self._serialize_session(session)
            return await self.short_term_store.set(
                f"session:{session.session_id}", 
                session_data, 
                self.short_term_ttl
            )
        except Exception as e:
            self.logger.error(f"Failed to save session {session.session_id}: {e}")
            return False
    
    def _serialize_session(self, session: ConversationSession) -> Dict[str, Any]:
        """序列化会话对象"""
        return {
            "session_id": session.session_id,
            "user_id": session.user_id,
            "created_at": session.created_at.isoformat(),
            "last_active": session.last_active.isoformat(),
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "message_id": msg.message_id,
                    "file_id": msg.file_id,
                    "analysis_result": msg.analysis_result,
                    "metadata": msg.metadata
                }
                for msg in session.messages
            ],
            "context": session.context,
            "associated_files": session.associated_files,
            "analysis_history": session.analysis_history
        }
    
    def _deserialize_session(self, session_data: Dict[str, Any]) -> ConversationSession:
        """反序列化会话对象"""
        messages = []
        for msg_data in session_data.get("messages", []):
            messages.append(ConversationMessage(
                role=msg_data["role"],
                content=msg_data["content"],
                timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                message_id=msg_data["message_id"],
                file_id=msg_data.get("file_id"),
                analysis_result=msg_data.get("analysis_result"),
                metadata=msg_data.get("metadata")
            ))
        
        return ConversationSession(
            session_id=session_data["session_id"],
            user_id=session_data["user_id"],
            created_at=datetime.fromisoformat(session_data["created_at"]),
            last_active=datetime.fromisoformat(session_data["last_active"]),
            messages=messages,
            context=session_data.get("context", {}),
            associated_files=session_data.get("associated_files", []),
            analysis_history=session_data.get("analysis_history", [])
        )


class UserPreferenceManager:
    """用户偏好管理器"""
    
    def __init__(self, long_term_store: Optional[BaseMemoryStore] = None):
        self.long_term_store = long_term_store or InMemoryStore()
        self.logger = logging.getLogger(__name__)
    
    async def get_user_preferences(self, user_id: str) -> Optional[UserPreference]:
        """获取用户偏好"""
        try:
            pref_data = await self.long_term_store.get(f"preferences:{user_id}")
            if pref_data:
                return UserPreference(**pref_data)
            return None
        except Exception as e:
            self.logger.error(f"Failed to get preferences for user {user_id}: {e}")
            return None
    
    async def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]) -> bool:
        """更新用户偏好"""
        try:
            existing_prefs = await self.get_user_preferences(user_id)
            
            if existing_prefs:
                # 更新现有偏好
                if "preferred_chart_types" in preferences:
                    existing_prefs.preferred_chart_types = preferences["preferred_chart_types"]
                if "analysis_patterns" in preferences:
                    existing_prefs.analysis_patterns.update(preferences["analysis_patterns"])
                existing_prefs.updated_at = datetime.now()
                pref_obj = existing_prefs
            else:
                # 创建新偏好
                pref_obj = UserPreference(
                    user_id=user_id,
                    preferred_chart_types=preferences.get("preferred_chart_types", []),
                    analysis_patterns=preferences.get("analysis_patterns", {}),
                    frequent_questions=preferences.get("frequent_questions", []),
                    domain_knowledge=preferences.get("domain_knowledge", {}),
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
            
            return await self.long_term_store.set(f"preferences:{user_id}", asdict(pref_obj))
            
        except Exception as e:
            self.logger.error(f"Failed to update preferences for user {user_id}: {e}")
            return False
    
    async def learn_from_interaction(self, user_id: str, interaction_data: Dict[str, Any]) -> bool:
        """从用户交互中学习偏好"""
        try:
            # 分析用户交互模式
            learned_preferences = {}
            
            # 学习图表偏好
            if "selected_chart_type" in interaction_data:
                chart_type = interaction_data["selected_chart_type"]
                prefs = await self.get_user_preferences(user_id)
                
                if prefs and chart_type not in prefs.preferred_chart_types:
                    learned_preferences["preferred_chart_types"] = prefs.preferred_chart_types + [chart_type]
                elif not prefs:
                    learned_preferences["preferred_chart_types"] = [chart_type]
            
            # 学习分析模式
            if "analysis_type" in interaction_data:
                analysis_pattern = {
                    "type": interaction_data["analysis_type"],
                    "timestamp": datetime.now().isoformat(),
                    "context": interaction_data.get("context", {})
                }
                learned_preferences["analysis_patterns"] = {
                    interaction_data["analysis_type"]: analysis_pattern
                }
            
            if learned_preferences:
                return await self.update_user_preferences(user_id, learned_preferences)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to learn from interaction for user {user_id}: {e}")
            return False


class IntegratedMemoryManager:
    """集成记忆管理器 - 统一管理所有记忆类型"""
    
    def __init__(self, short_term_store: Optional[BaseMemoryStore] = None, 
                 long_term_store: Optional[BaseMemoryStore] = None):
        self.conversation_manager = ConversationMemoryManager(short_term_store)
        self.preference_manager = UserPreferenceManager(long_term_store)
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> bool:
        """初始化记忆管理器"""
        try:
            self.logger.info("Integrated Memory Manager initialized successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize memory manager: {e}")
            return False
    
    async def start_conversation(self, user_id: str, initial_context: Optional[Dict[str, Any]] = None) -> str:
        """开始新对话"""
        session_id = await self.conversation_manager.create_session(user_id, initial_context)
        
        # 加载用户偏好到会话上下文
        preferences = await self.preference_manager.get_user_preferences(user_id)
        if preferences:
            context_update = {
                "user_preferences": {
                    "preferred_chart_types": preferences.preferred_chart_types,
                    "analysis_patterns": preferences.analysis_patterns
                }
            }
            await self.conversation_manager.update_session_context(session_id, context_update)
        
        return session_id
    
    async def process_user_message(
        self, 
        session_id: str, 
        message: str, 
        file_id: Optional[str] = None,
        analysis_result: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """处理用户消息并更新记忆"""
        try:
            # 添加用户消息
            await self.conversation_manager.add_message(
                session_id, "user", message, file_id, metadata={"processed_at": datetime.now().isoformat()}
            )
            
            # 获取对话上下文
            context = await self.conversation_manager.get_conversation_context(session_id, max_messages=10)
            
            # 获取关联文件
            associated_files = await self.conversation_manager.get_associated_files(session_id)
            
            # 获取分析历史
            analysis_history = await self.conversation_manager.get_analysis_history(session_id)
            
            return {
                "session_id": session_id,
                "context": context,
                "associated_files": associated_files,
                "analysis_history": analysis_history,
                "context_length": len(context)
            }
            
        except Exception as e:
            self.logger.error(f"Failed to process user message for session {session_id}: {e}")
            return {}
    
    async def add_assistant_response(
        self, 
        session_id: str, 
        response: str, 
        analysis_result: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加助手响应"""
        return await self.conversation_manager.add_message(
            session_id, "assistant", response, analysis_result=analysis_result
        )
    
    async def learn_from_interaction(self, session_id: str, interaction_data: Dict[str, Any]) -> bool:
        """从交互中学习用户偏好"""
        try:
            session = await self.conversation_manager.get_session(session_id)
            if session:
                return await self.preference_manager.learn_from_interaction(
                    session.user_id, interaction_data
                )
            return False
        except Exception as e:
            self.logger.error(f"Failed to learn from interaction for session {session_id}: {e}")
            return False
    
    async def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆系统统计信息"""
        try:
            # 这里应该实现具体的统计逻辑
            return {
                "total_sessions": 0,  # 实际应该查询存储
                "active_sessions": 0,
                "total_users": 0,
                "memory_usage": "unknown",
                "status": "operational"
            }
        except Exception as e:
            self.logger.error(f"Failed to get memory stats: {e}")
            return {"status": "error", "error": str(e)}