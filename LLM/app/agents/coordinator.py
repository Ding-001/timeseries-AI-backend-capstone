"""
Multi-Agent Coordinator - 多智能体协调器
基于LangChain框架实现智能体之间的协作和任务分发
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
import uuid

from .base_agent import BaseAgent, AgentRequest, AgentResponse
from .data_manager import DataManagerAgent
from .analyst import AnalystAgent
from .visualizer import VisualizationAgent
# from .predictor import PredictorAgent  # 暂时禁用TFT预测智能体
from app.services.model_manager import ModelManager
from app.services.memory_manager import IntegratedMemoryManager
from app.services.redis_store import RedisMemoryStoreFactory
from app.utils.report_generator import IAQReportGenerator


@dataclass
class CollaborationRequest:
    """多智能体协作请求"""
    request_id: str
    user_id: str
    task_type: str  # 'analyze_file', 'chat_analysis', 'create_report'
    data: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None
    priority: str = "normal"  # 'low', 'normal', 'high'


@dataclass
class CollaborationResult:
    """多智能体协作结果"""
    request_id: str
    success: bool
    results: Dict[str, Any]
    agent_executions: List[Dict[str, Any]]
    total_execution_time: float
    error: Optional[str] = None


class MultiAgentCoordinator(BaseAgent):
    """
    多智能体协调器
    
    核心职责：
    1. 接收用户请求并分解为子任务
    2. 协调不同智能体执行任务
    3. 整合各智能体的执行结果
    4. 管理智能体间的数据流转
    """
    
    def __init__(self, model_manager: ModelManager, storage_path: str = "storage"):
        super().__init__("Coordinator", model_manager)
        self.storage_path = storage_path
        
        # 初始化子智能体
        self.data_manager = DataManagerAgent(model_manager, storage_path)
        self.analyst = AnalystAgent(model_manager, rag_store_path=f"{storage_path}/rag/chromadb")
        self.visualizer = VisualizationAgent(model_manager, f"{storage_path}/charts")
        # self.predictor = PredictorAgent()  # 暂时禁用
        
        # 初始化记忆管理系统
        self.memory_manager = None
        
        # 初始化报告生成器
        self.report_generator = IAQReportGenerator(f"{storage_path}/reports")
        
        # 协作历史
        self.collaboration_history = []
        
    async def _initialize_agent(self):
        """初始化协调器和所有子智能体"""
        self.logger.info("Initializing Multi-Agent Coordinator...")
        
        # 初始化所有子智能体
        agents = [
            ("DataManager", self.data_manager),
            ("Analyst", self.analyst), 
            ("Visualizer", self.visualizer),
            # ("Predictor", self.predictor)  # 暂时禁用
        ]
        
        initialization_results = []
        for name, agent in agents:
            try:
                success = await agent.initialize()
                initialization_results.append((name, success))
                self.logger.info(f"{name} initialization: {'✅' if success else '❌'}")
            except Exception as e:
                self.logger.error(f"Failed to initialize {name}: {e}")
                initialization_results.append((name, False))
        
        # 检查初始化状态
        successful_agents = sum(1 for _, success in initialization_results if success)
        total_agents = len(initialization_results)
        
        self.logger.info(f"Coordinator initialization: {successful_agents}/{total_agents} agents ready")
        
        # 初始化记忆管理系统
        await self._initialize_memory_manager()
        
        # 设置协调器能力
        self.capabilities = [
            "task_decomposition",
            "agent_coordination",
            "result_integration",
            "workflow_management",
            "multi_agent_collaboration",
            "conversation_memory",
            "user_preference_learning"
        ]
        
        # 协调器准备就绪
        if successful_agents >= 2:  # 至少需要2个智能体工作
            self.logger.info("🎉 Multi-Agent Coordinator ready for collaboration!")
        else:
            self.logger.warning("⚠️ Coordinator has limited functionality due to agent initialization issues")
    
    async def _initialize_memory_manager(self):
        """初始化记忆管理系统"""
        self.logger.info("Initializing Memory Management System...")
        
        try:
            # 尝试连接Redis
            redis_available = await RedisMemoryStoreFactory.test_connection()
            
            if redis_available:
                from app.services.redis_store import RedisStore
                short_term_store = RedisStore(db=0)  # 短期记忆
                long_term_store = RedisStore(db=1)   # 长期记忆
                self.logger.info("✅ Using Redis for memory storage")
            else:
                self.logger.warning("⚠️ Redis not available, using in-memory storage")
                short_term_store = None  # 将使用默认的InMemoryStore
                long_term_store = None
            
            # 初始化集成记忆管理器
            self.memory_manager = IntegratedMemoryManager(short_term_store, long_term_store)
            await self.memory_manager.initialize()
            
            self.logger.info("✅ Memory Management System initialized")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize memory system: {e}")
            # 创建基础内存管理器作为后备
            self.memory_manager = IntegratedMemoryManager()
            await self.memory_manager.initialize()
    
    async def process_request(self, request: AgentRequest) -> AgentResponse:
        """处理协作请求"""
        try:
            if request.request_type == "collaborate":
                result, exec_time = await self._measure_execution_time(
                    self._handle_collaboration, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "analyze_file":
                result, exec_time = await self._measure_execution_time(
                    self._analyze_file_collaboration, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "chat_with_data":
                result, exec_time = await self._measure_execution_time(
                    self._chat_collaboration, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "chat_with_memory":
                result, exec_time = await self._measure_execution_time(
                    self._memory_enhanced_chat, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "generate_report":
                result, exec_time = await self._measure_execution_time(
                    self._generate_professional_report, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "predict_iaq":
                result, exec_time = await self._measure_execution_time(
                    self._predict_iaq_collaboration, request.data
                )
                return self._create_success_response(result, exec_time)
                
            else:
                return self._create_error_response(f"Unsupported request type: {request.request_type}")
                
        except Exception as e:
            self.logger.error(f"Error processing coordination request: {e}")
            return self._create_error_response(str(e))
    
    def get_capabilities(self) -> List[str]:
        """返回协调器能力列表"""
        return self.capabilities
    
    async def _handle_collaboration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """处理通用协作请求"""
        collaboration_request = CollaborationRequest(
            request_id=data.get("request_id", str(uuid.uuid4())),
            user_id=data.get("user_id", "default_user"),
            task_type=data.get("task_type", "analyze_file"),
            data=data.get("data", {}),
            context=data.get("context"),
            priority=data.get("priority", "normal")
        )
        
        if collaboration_request.task_type == "analyze_file":
            return await self._analyze_file_collaboration(collaboration_request.data)
        elif collaboration_request.task_type == "chat_analysis":
            return await self._chat_collaboration(collaboration_request.data)
        elif collaboration_request.task_type == "create_report":
            return await self._create_report_collaboration(collaboration_request.data)
        elif collaboration_request.task_type == "predict_iaq":
            return await self._predict_iaq_collaboration(collaboration_request.data)
        else:
            raise ValueError(f"Unsupported collaboration task: {collaboration_request.task_type}")
    
    async def _analyze_file_collaboration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """文件分析协作流程"""
        execution_log = []
        start_time = datetime.now()
        
        try:
            # Step 1: 数据管理器获取文件信息
            self.logger.info("🗂️ Step 1: Retrieving file information...")
            file_id = data.get("file_id")
            
            if not file_id:
                raise ValueError("file_id is required for file analysis")
            
            file_request = AgentRequest(
                request_id=f"file_info_{uuid.uuid4()}",
                user_id=data.get("user_id", "default_user"),
                request_type="get_file_info",
                data={"file_id": file_id}
            )
            
            file_response = await self.data_manager.process_request(file_request)
            execution_log.append({
                "agent": "DataManager",
                "task": "get_file_info",
                "success": file_response.success,
                "execution_time": file_response.execution_time
            })
            
            if not file_response.success:
                raise Exception(f"Failed to get file info: {file_response.error}")
            
            file_info = file_response.data
            
            # Step 2: 分析师分析数据
            self.logger.info("🧠 Step 2: Analyzing data...")
            analysis_data = {
                "question": data.get("question", "Analyze this data"),
                "data_info": {
                    "columns": file_info.get("data_summary", {}).get("basic_info", {}).get("columns", []),
                    "row_count": file_info.get("data_summary", {}).get("basic_info", {}).get("row_count", 0)
                },
                "data_content": self._extract_data_content(file_info)
            }
            
            analysis_request = AgentRequest(
                request_id=f"analysis_{uuid.uuid4()}",
                user_id=data.get("user_id", "default_user"),
                request_type="analyze_data",
                data=analysis_data
            )
            
            analysis_response = await self.analyst.process_request(analysis_request)
            execution_log.append({
                "agent": "Analyst",
                "task": "analyze_data",
                "success": analysis_response.success,
                "execution_time": analysis_response.execution_time
            })
            
            # Step 3: 可视化结果（如果请求包含可视化）
            visualization_result = None
            if data.get("include_visualization", True):
                self.logger.info("📊 Step 3: Creating visualization...")
                
                vis_request = AgentRequest(
                    request_id=f"visualization_{uuid.uuid4()}",
                    user_id=data.get("user_id", "default_user"),
                    request_type="create_visualization",
                    data={"data_content": self._extract_data_content(file_info)}
                )
                
                vis_response = await self.visualizer.process_request(vis_request)
                execution_log.append({
                    "agent": "Visualizer",
                    "task": "create_visualization",
                    "success": vis_response.success,
                    "execution_time": vis_response.execution_time
                })
                
                if vis_response.success:
                    visualization_result = vis_response.data
            
            # Step 4: 整合结果
            total_time = (datetime.now() - start_time).total_seconds()
            
            integrated_result = {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "file_info": file_info,
                "analysis": analysis_response.data if analysis_response.success else None,
                "visualization": visualization_result,
                "execution_log": execution_log,
                "total_execution_time": total_time,
                "summary": await self._create_collaboration_summary(
                    analysis_response.data if analysis_response.success else None,
                    visualization_result
                )
            }
            
            # 记录协作历史
            self.collaboration_history.append({
                "request_id": integrated_result["request_id"],
                "timestamp": start_time.isoformat(),
                "task_type": "analyze_file",
                "success": True,
                "agents_used": [log["agent"] for log in execution_log],
                "total_time": total_time
            })
            
            return integrated_result
            
        except Exception as e:
            self.logger.error(f"File analysis collaboration failed: {e}")
            return {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "success": False,
                "error": str(e),
                "execution_log": execution_log,
                "total_execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _chat_collaboration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """对话分析协作流程"""
        execution_log = []
        start_time = datetime.now()
        
        try:
            message = data.get("message", "")
            file_id = data.get("file_id")
            
            if not message:
                raise ValueError("message is required for chat analysis")
            
            # Step 1: 如果有文件ID，获取文件信息
            file_info = None
            if file_id:
                self.logger.info("🗂️ Step 1: Retrieving file for chat context...")
                file_request = AgentRequest(
                    request_id=f"chat_file_{uuid.uuid4()}",
                    user_id=data.get("user_id", "default_user"),
                    request_type="get_file_info",
                    data={"file_id": file_id}
                )
                
                file_response = await self.data_manager.process_request(file_request)
                execution_log.append({
                    "agent": "DataManager",
                    "task": "get_file_info",
                    "success": file_response.success,
                    "execution_time": file_response.execution_time
                })
                
                if file_response.success:
                    file_info = file_response.data
            
            # Step 2: 分析用户意图和问题
            self.logger.info("🧠 Step 2: Analyzing user intent and question...")
            
            chat_analysis_data = {
                "question": message,
                "data_info": file_info.get("data_summary", {}).get("basic_info", {}) if file_info else {},
                "data_content": self._extract_data_content(file_info) if file_info else {}
            }
            
            analysis_request = AgentRequest(
                request_id=f"chat_analysis_{uuid.uuid4()}",
                user_id=data.get("user_id", "default_user"),
                request_type="clarify_intent",
                data=chat_analysis_data
            )
            
            intent_response = await self.analyst.process_request(analysis_request)
            execution_log.append({
                "agent": "Analyst",
                "task": "clarify_intent",
                "success": intent_response.success,
                "execution_time": intent_response.execution_time
            })
            
            # Step 3: 基于意图执行分析
            analysis_result = None
            if intent_response.success and file_info:
                analysis_request = AgentRequest(
                    request_id=f"chat_data_analysis_{uuid.uuid4()}",
                    user_id=data.get("user_id", "default_user"),
                    request_type="analyze_data",
                    data=chat_analysis_data
                )
                
                analysis_response = await self.analyst.process_request(analysis_request)
                execution_log.append({
                    "agent": "Analyst",
                    "task": "analyze_data",
                    "success": analysis_response.success,
                    "execution_time": analysis_response.execution_time
                })
                
                if analysis_response.success:
                    analysis_result = analysis_response.data
            
            # Step 4: 生成对话响应
            total_time = (datetime.now() - start_time).total_seconds()
            
            chat_result = {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "message": message,
                "intent": intent_response.data if intent_response.success else None,
                "analysis": analysis_result,
                "response": await self._generate_chat_response(message, intent_response.data, analysis_result),
                "file_context": file_id,
                "execution_log": execution_log,
                "total_execution_time": total_time
            }
            
            return chat_result
            
        except Exception as e:
            self.logger.error(f"Chat collaboration failed: {e}")
            return {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "success": False,
                "error": str(e),
                "execution_log": execution_log,
                "total_execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _create_report_collaboration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """报告生成协作流程"""
        # 这里可以实现复杂的报告生成逻辑
        return {
            "report_type": "comprehensive_analysis",
            "status": "not_implemented",
            "message": "Report generation feature coming soon"
        }
    
    def _extract_data_content(self, file_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """从文件信息中提取数据内容"""
        if not file_info:
            return {}
        
        data_content = {}
        preview_data = file_info.get("data_summary", {}).get("preview", [])
        
        if preview_data:
            # 将预览数据转换为列表格式
            for row in preview_data:
                for key, value in row.items():
                    if key not in data_content:
                        data_content[key] = []
                    # 确保所有字段都有值，即使不是数值
                    data_content[key].append(value)
        
        return data_content
    
    async def _create_collaboration_summary(
        self, 
        analysis_result: Optional[Dict[str, Any]], 
        visualization_result: Optional[Dict[str, Any]]
    ) -> str:
        """创建协作摘要"""
        summary_parts = []
        
        if analysis_result:
            insights = analysis_result.get("insights", [])
            if insights:
                summary_parts.append(f"Generated {len(insights)} analytical insights")
        
        if visualization_result:
            chart_type = visualization_result.get("selected_chart", "unknown")
            summary_parts.append(f"Created {chart_type} visualization")
        
        if not summary_parts:
            return "Multi-agent collaboration completed with basic processing"
        
        return f"Multi-agent collaboration completed: {', '.join(summary_parts)}"
    
    async def _generate_chat_response(
        self, 
        message: str, 
        intent: Optional[Dict[str, Any]], 
        analysis: Optional[Dict[str, Any]]
    ) -> str:
        """生成对话响应"""
        if not analysis:
            return f"I understand you're asking: '{message}'. However, I need access to your data to provide specific insights."
        
        insights = analysis.get("insights", [])
        if insights:
            response = f"Based on your question '{message}', I found {len(insights)} key insights:\n\n"
            for i, insight in enumerate(insights, 1):
                response += f"{i}. **{insight['title']}**: {insight['insight']}\n"
            return response
        
        return f"I analyzed your data regarding '{message}', but didn't find significant patterns to report."
    
    async def get_collaboration_stats(self) -> Dict[str, Any]:
        """获取协作统计信息"""
        return {
            "total_collaborations": len(self.collaboration_history),
            "agents_status": {
                "data_manager": self.data_manager.is_initialized,
                "analyst": self.analyst.is_initialized,
                "visualizer": self.visualizer.is_initialized
            },
            "recent_collaborations": self.collaboration_history[-5:] if self.collaboration_history else [],
            "average_execution_time": sum(c.get("total_time", 0) for c in self.collaboration_history) / len(self.collaboration_history) if self.collaboration_history else 0
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """协调器健康检查"""
        base_health = await super().health_check()
        
        # 添加子智能体状态
        agent_health = {}
        agents = [
            ("data_manager", self.data_manager),
            ("analyst", self.analyst),
            ("visualizer", self.visualizer),
            # ("predictor", self.predictor)  # 暂时禁用
        ]
        
        for name, agent in agents:
            try:
                agent_health[name] = await agent.health_check()
            except Exception as e:
                agent_health[name] = {"error": str(e), "is_initialized": False}
        
        base_health["sub_agents"] = agent_health
        base_health["collaboration_stats"] = await self.get_collaboration_stats()
        
        # 添加记忆系统状态
        if self.memory_manager:
            try:
                memory_stats = await self.memory_manager.get_memory_stats()
                base_health["memory_system"] = memory_stats
            except Exception as e:
                base_health["memory_system"] = {"status": "error", "error": str(e)}
        
        return base_health
    
    async def _memory_enhanced_chat(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """带记忆增强的对话协作"""
        execution_log = []
        start_time = datetime.now()
        
        try:
            message = data.get("message", "")
            user_id = data.get("user_id", "default_user")
            session_id = data.get("session_id")
            file_id = data.get("file_id")
            
            if not message:
                raise ValueError("message is required for chat analysis")
            
            # Step 1: 获取或创建会话
            self.logger.info("🧠 Step 1: Managing conversation session...")
            
            if not session_id:
                # 创建新会话
                session_id = await self.memory_manager.start_conversation(
                    user_id, 
                    initial_context={
                        "domain": "data_analysis",
                        "created_via": "chat_api"
                    }
                )
                self.logger.info(f"Created new session: {session_id}")
            
            # Step 2: 处理用户消息并获取上下文
            self.logger.info("💭 Step 2: Processing user message with memory...")
            
            memory_context = await self.memory_manager.process_user_message(
                session_id, message, file_id
            )
            
            execution_log.append({
                "agent": "MemoryManager",
                "task": "process_user_message",
                "success": True,
                "execution_time": 0.01,
                "context_length": memory_context.get("context_length", 0)
            })
            
            # Step 3: 如果有文件ID，获取文件信息
            file_info = None
            if file_id:
                self.logger.info("🗂️ Step 3: Retrieving file information...")
                
                file_request = AgentRequest(
                    request_id=f"memory_chat_file_{uuid.uuid4()}",
                    user_id=user_id,
                    request_type="get_file_info",
                    data={"file_id": file_id}
                )
                
                file_response = await self.data_manager.process_request(file_request)
                execution_log.append({
                    "agent": "DataManager",
                    "task": "get_file_info",
                    "success": file_response.success,
                    "execution_time": file_response.execution_time
                })
                
                if file_response.success:
                    file_info = file_response.data
            
            # Step 4: 使用上下文进行智能分析
            self.logger.info("🧠 Step 4: Analyzing with conversation context...")
            
            # 构建增强的分析数据，包含对话历史
            enhanced_analysis_data = {
                "question": message,
                "conversation_context": memory_context.get("context", []),
                "associated_files": memory_context.get("associated_files", []),
                "analysis_history": memory_context.get("analysis_history", []),
                "data_info": file_info.get("data_summary", {}).get("basic_info", {}) if file_info else {},
                "data_content": self._extract_data_content(file_info) if file_info else {}
            }
            
            # 意图分析 (考虑对话历史)
            analysis_request = AgentRequest(
                request_id=f"memory_chat_analysis_{uuid.uuid4()}",
                user_id=user_id,
                request_type="clarify_intent",
                data=enhanced_analysis_data
            )
            
            intent_response = await self.analyst.process_request(analysis_request)
            execution_log.append({
                "agent": "Analyst",
                "task": "clarify_intent_with_memory",
                "success": intent_response.success,
                "execution_time": intent_response.execution_time
            })
            
            # Step 5: 基于意图和历史执行分析
            analysis_result = None
            if intent_response.success and (file_info or memory_context.get("associated_files")):
                
                analysis_request = AgentRequest(
                    request_id=f"memory_chat_data_analysis_{uuid.uuid4()}",
                    user_id=user_id,
                    request_type="analyze_data", 
                    data=enhanced_analysis_data
                )
                
                analysis_response = await self.analyst.process_request(analysis_request)
                execution_log.append({
                    "agent": "Analyst", 
                    "task": "analyze_data_with_context",
                    "success": analysis_response.success,
                    "execution_time": analysis_response.execution_time
                })
                
                if analysis_response.success:
                    analysis_result = analysis_response.data
            
            # Step 6: 生成上下文感知的响应
            assistant_response = await self._generate_memory_aware_response(
                message, 
                intent_response.data if intent_response.success else None,
                analysis_result,
                memory_context
            )
            
            # Step 7: 保存助手响应到记忆
            await self.memory_manager.add_assistant_response(
                session_id,
                assistant_response,
                analysis_result
            )
            
            # Step 8: 学习用户偏好
            if analysis_result:
                interaction_data = {
                    "analysis_type": analysis_result.get("strategy", {}).get("intent_type"),
                    "selected_chart_type": "auto_selected",
                    "context": {
                        "domain": "data_analysis",
                        "session_context": True
                    }
                }
                await self.memory_manager.learn_from_interaction(session_id, interaction_data)
            
            # 计算总执行时间
            total_time = (datetime.now() - start_time).total_seconds()
            
            # 返回结果
            result = {
                "session_id": session_id,
                "message": message,
                "response": assistant_response,
                "intent": intent_response.data if intent_response.success else None,
                "analysis": analysis_result,
                "memory_context": {
                    "context_length": memory_context.get("context_length", 0),
                    "associated_files": memory_context.get("associated_files", []),
                    "analysis_history_count": len(memory_context.get("analysis_history", []))
                },
                "execution_log": execution_log,
                "total_execution_time": total_time
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Memory-enhanced chat collaboration failed: {e}")
            return {
                "session_id": data.get("session_id"),
                "success": False,
                "error": str(e),
                "execution_log": execution_log,
                "total_execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _generate_memory_aware_response(
        self,
        message: str,
        intent: Optional[Dict[str, Any]],
        analysis: Optional[Dict[str, Any]],
        memory_context: Dict[str, Any]
    ) -> str:
        """生成记忆感知的响应"""
        try:
            # 分析对话历史和上下文
            context_msgs = memory_context.get("context", [])
            associated_files = memory_context.get("associated_files", [])
            analysis_history = memory_context.get("analysis_history", [])
            
            # 构建上下文感知的响应
            response_parts = []
            
            # 如果有分析结果，优先展示
            if analysis:
                insights = analysis.get("insights", [])
                if insights:
                    response_parts.append(f"根据您的数据分析，我发现了 {len(insights)} 个关键洞察：\n")
                    for i, insight in enumerate(insights, 1):
                        response_parts.append(f"{i}. **{insight['title']}**: {insight['insight']}")
            
            # 如果是引用历史分析的问题
            elif len(analysis_history) > 0 and any(word in message.lower() for word in ["上次", "之前", "历史", "previous", "last"]):
                response_parts.append(f"基于我们之前的 {len(analysis_history)} 次分析历史，")
                if len(associated_files) > 1:
                    response_parts.append(f"您已经分析过 {len(associated_files)} 个文件。")
                response_parts.append("请告诉我具体想了解哪个方面的对比或趋势。")
            
            # 如果有多个关联文件，提供文件上下文
            elif len(associated_files) > 1:
                response_parts.append(f"我注意到您在本次对话中涉及了 {len(associated_files)} 个数据文件。")
                response_parts.append("我可以帮您进行跨文件的对比分析。")
            
            # 如果是新对话但没有足够信息
            elif len(context_msgs) <= 2:
                response_parts.append("欢迎使用数据分析服务！")
                response_parts.append("请上传您的数据文件，我将为您提供智能分析和洞察。")
            
            # 默认响应
            else:
                response_parts.append(f"我理解您的问题：'{message}'。")
                if not analysis:
                    response_parts.append("为了提供更准确的分析，请确保上传了相关的数据文件。")
                else:
                    response_parts.append("让我为您进一步分析数据。")
            
            return "\n".join(response_parts)
            
        except Exception as e:
            self.logger.error(f"Failed to generate memory-aware response: {e}")
            return f"我正在处理您的问题：'{message}'，但遇到了一些技术困难。请稍后再试。"
    
    async def _generate_professional_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """生成专业IAQ分析报告"""
        execution_log = []
        start_time = datetime.now()
        
        try:
            # 获取文件ID或使用现有分析结果
            file_id = data.get("file_id")
            existing_analysis = data.get("analysis_results")
            
            analysis_results = None
            
            if existing_analysis:
                # 使用现有分析结果
                analysis_results = existing_analysis
                self.logger.info("Using existing analysis results for report generation")
            elif file_id:
                # 执行完整分析
                self.logger.info("🧠 Step 1: Performing comprehensive analysis for report...")
                
                analysis_request = AgentRequest(
                    request_id=f"report_analysis_{uuid.uuid4()}",
                    user_id=data.get("user_id", "default_user"),
                    request_type="analyze_file",
                    data={
                        "file_id": file_id,
                        "question": "Generate comprehensive IAQ analysis for professional report",
                        "include_visualization": False  # 报告会自己生成图表
                    }
                )
                
                analysis_response = await self._analyze_file_collaboration(analysis_request.data)
                execution_log.append({
                    "agent": "MultiAgent_Analysis",
                    "task": "comprehensive_analysis",
                    "success": not analysis_response.get("error"),
                    "execution_time": (datetime.now() - start_time).total_seconds()
                })
                
                if analysis_response.get("error"):
                    raise Exception(f"Analysis failed: {analysis_response['error']}")
                
                analysis_results = analysis_response
            else:
                raise ValueError("Either file_id or analysis_results must be provided")
            
            # Step 2: 准备报告元数据
            self.logger.info("📋 Step 2: Preparing report metadata...")
            
            metadata = {
                "building_name": data.get("building_name", "Building Analysis"),
                "analysis_date": datetime.now(),
                "report_type": data.get("report_type", "comprehensive"),
                "analyst": "IAQ Analysis System",
                "standards_applied": ["ASHRAE 62.1", "ASHRAE 55", "WHO Guidelines", "AS 1668.2"]
            }
            
            # Step 3: 生成PDF报告
            self.logger.info("📊 Step 3: Generating professional PDF report...")
            
            report_path = await self.report_generator.generate_report(
                analysis_results=analysis_results,
                metadata=metadata
            )
            
            execution_log.append({
                "agent": "ReportGenerator",
                "task": "pdf_generation",
                "success": True,
                "execution_time": (datetime.now() - start_time).total_seconds(),
                "output_path": report_path
            })
            
            # Step 4: 生成报告摘要
            self.logger.info("📝 Step 4: Creating report summary...")
            
            report_summary = await self._create_report_summary(analysis_results, report_path)
            
            total_time = (datetime.now() - start_time).total_seconds()
            
            # 记录协作历史
            self.collaboration_history.append({
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "timestamp": start_time.isoformat(),
                "task_type": "generate_report",
                "success": True,
                "agents_used": [log["agent"] for log in execution_log],
                "total_time": total_time,
                "output_file": report_path
            })
            
            return {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "success": True,
                "report_path": report_path,
                "report_summary": report_summary,
                "metadata": metadata,
                "execution_log": execution_log,
                "total_execution_time": total_time,
                "file_size_mb": self._get_file_size_mb(report_path)
            }
            
        except Exception as e:
            self.logger.error(f"Professional report generation failed: {e}")
            return {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "success": False,
                "error": str(e),
                "execution_log": execution_log,
                "total_execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    async def _create_report_summary(self, analysis_results: Dict[str, Any], report_path: str) -> Dict[str, Any]:
        """创建报告摘要"""
        try:
            compliance = analysis_results.get("compliance", {})
            insights = analysis_results.get("insights", [])
            statistics = analysis_results.get("analysis_results", {}).get("statistics", {})
            
            # 计算关键指标
            total_insights = len(insights)
            high_confidence_insights = len([i for i in insights if i.get("confidence", 0) > 0.8])
            violations = len(compliance.get("violations", []))
            warnings = len(compliance.get("warnings", []))
            
            # 生成摘要
            summary = {
                "overall_status": "Compliant" if compliance.get("overall_compliance") else "Non-Compliant",
                "key_metrics": {
                    "total_insights": total_insights,
                    "high_confidence_insights": high_confidence_insights,
                    "violations": violations,
                    "warnings": warnings,
                    "metrics_analyzed": len(statistics)
                },
                "top_findings": [
                    insight.get("title", "") for insight in 
                    sorted(insights, key=lambda x: x.get("confidence", 0), reverse=True)[:3]
                ],
                "report_details": {
                    "file_path": report_path,
                    "generated_at": datetime.now().isoformat(),
                    "page_count": "Multi-page professional report",
                    "format": "PDF"
                }
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Failed to create report summary: {e}")
            return {"error": str(e)}
    
    def _get_file_size_mb(self, file_path: str) -> float:
        """获取文件大小（MB）"""
        try:
            from pathlib import Path
            size_bytes = Path(file_path).stat().st_size
            return round(size_bytes / (1024 * 1024), 2)
        except Exception:
            return 0.0
    
    async def _predict_iaq_collaboration(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """IAQ预测协作流程"""
        execution_log = []
        start_time = datetime.now()
        
        try:
            # Step 1: 数据管理器获取数据文件
            self.logger.info("🗂️ Step 1: Retrieving data for prediction...")
            file_id = data.get("file_id")
            
            if not file_id:
                raise ValueError("file_id is required for IAQ prediction")
            
            file_request = AgentRequest(
                request_id=f"predict_file_{uuid.uuid4()}",
                user_id=data.get("user_id", "default_user"),
                request_type="get_file_info",
                data={"file_id": file_id}
            )
            
            file_response = await self.data_manager.process_request(file_request)
            execution_log.append({
                "agent": "DataManager",
                "task": "get_file_info",
                "success": file_response.success,
                "execution_time": file_response.execution_time
            })
            
            if not file_response.success:
                raise Exception(f"Failed to get file info: {file_response.error}")
            
            file_info = file_response.data
            
            # Step 2: TFT预测智能体执行预测
            self.logger.info("🔮 Step 2: Executing TFT prediction...")
            
            # 构建预测请求数据
            prediction_data = {
                "data": self._prepare_prediction_data(file_info),
                "prediction_hours": data.get("prediction_hours", 24),
                "target_variables": data.get("target_variables", ["Temp", "CO2", "Humidity", "Occupancy"])
            }
            
            # prediction_result = await self.predictor.process(prediction_data)  # 暂时禁用
            prediction_result = {"success": False, "message": "Predictor disabled"}
            execution_log.append({
                "agent": "Predictor",
                "task": "tft_prediction",
                "success": prediction_result.get("success", False),
                "execution_time": 0.5  # TFT预测时间估算
            })
            
            if not prediction_result.get("success"):
                raise Exception(f"Prediction failed: {prediction_result.get('error', 'Unknown error')}")
            
            # Step 3: 分析师分析预测结果
            self.logger.info("🧠 Step 3: Analyzing prediction results...")
            
            analysis_data = {
                "question": data.get("question", "Analyze the IAQ prediction results"),
                "prediction_results": prediction_result,
                "data_info": {
                    "columns": file_info.get("data_summary", {}).get("basic_info", {}).get("columns", []),
                    "row_count": file_info.get("data_summary", {}).get("basic_info", {}).get("row_count", 0)
                }
            }
            
            analysis_request = AgentRequest(
                request_id=f"predict_analysis_{uuid.uuid4()}",
                user_id=data.get("user_id", "default_user"),
                request_type="analyze_predictions",
                data=analysis_data
            )
            
            analysis_response = await self.analyst.process_request(analysis_request)
            execution_log.append({
                "agent": "Analyst",
                "task": "analyze_predictions",
                "success": analysis_response.success,
                "execution_time": analysis_response.execution_time
            })
            
            # Step 4: 可视化预测结果（如果请求包含可视化）
            visualization_result = None
            if data.get("include_visualization", True):
                self.logger.info("📊 Step 4: Creating prediction visualization...")
                
                vis_data = {
                    "prediction_data": prediction_result,
                    "chart_type": data.get("chart_type", "time_series"),
                    "target_variables": prediction_data["target_variables"]
                }
                
                vis_request = AgentRequest(
                    request_id=f"predict_visualization_{uuid.uuid4()}",
                    user_id=data.get("user_id", "default_user"),
                    request_type="create_prediction_chart",
                    data=vis_data
                )
                
                vis_response = await self.visualizer.process_request(vis_request)
                execution_log.append({
                    "agent": "Visualizer", 
                    "task": "create_prediction_chart",
                    "success": vis_response.success,
                    "execution_time": vis_response.execution_time
                })
                
                if vis_response.success:
                    visualization_result = vis_response.data
            
            # Step 5: 整合预测结果
            total_time = (datetime.now() - start_time).total_seconds()
            
            integrated_result = {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "prediction_results": prediction_result,
                "analysis": analysis_response.data if analysis_response.success else None,
                "visualization": visualization_result,
                "execution_log": execution_log,
                "total_execution_time": total_time,
                "summary": await self._create_prediction_summary(
                    prediction_result,
                    analysis_response.data if analysis_response.success else None
                )
            }
            
            # 记录协作历史
            self.collaboration_history.append({
                "request_id": integrated_result["request_id"],
                "timestamp": start_time.isoformat(),
                "task_type": "predict_iaq",
                "success": True,
                "agents_used": [log["agent"] for log in execution_log],
                "total_time": total_time
            })
            
            return integrated_result
            
        except Exception as e:
            self.logger.error(f"IAQ prediction collaboration failed: {e}")
            return {
                "request_id": data.get("request_id", str(uuid.uuid4())),
                "success": False,
                "error": str(e),
                "execution_log": execution_log,
                "total_execution_time": (datetime.now() - start_time).total_seconds()
            }
    
    def _prepare_prediction_data(self, file_info: Dict[str, Any]) -> str:
        """准备TFT预测所需的数据格式"""
        try:
            # 从文件信息中提取文件路径
            file_path = file_info.get("file_path")
            if file_path:
                return file_path
            
            # 如果没有直接路径，尝试从预览数据构建DataFrame
            preview_data = file_info.get("data_summary", {}).get("preview", [])
            if preview_data:
                import pandas as pd
                import tempfile
                
                # 创建DataFrame
                df = pd.DataFrame(preview_data)
                
                # 保存为临时文件
                temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
                df.to_csv(temp_file.name, index=False)
                temp_file.close()
                
                return temp_file.name
            
            raise ValueError("No usable data found in file_info")
            
        except Exception as e:
            self.logger.error(f"Failed to prepare prediction data: {e}")
            raise e
    
    async def _create_prediction_summary(
        self,
        prediction_result: Dict[str, Any],
        analysis_result: Optional[Dict[str, Any]]
    ) -> str:
        """创建预测摘要"""
        try:
            summary_parts = []
            
            # 预测基本信息
            metadata = prediction_result.get("metadata", {})
            rooms_predicted = metadata.get("rooms_predicted", 0)
            prediction_hours = metadata.get("prediction_hours", 24)
            
            summary_parts.append(f"Generated {prediction_hours}-hour predictions for {rooms_predicted} rooms")
            
            # 预测洞察
            if prediction_result.get("analysis", {}).get("insights"):
                insights_count = len(prediction_result["analysis"]["insights"])
                summary_parts.append(f"Identified {insights_count} prediction insights")
            
            # 分析结果
            if analysis_result:
                insights = analysis_result.get("insights", [])
                if insights:
                    summary_parts.append(f"Generated {len(insights)} analytical insights about predictions")
            
            if not summary_parts:
                return "IAQ prediction collaboration completed with basic processing"
            
            return f"IAQ prediction collaboration completed: {', '.join(summary_parts)}"
            
        except Exception as e:
            self.logger.error(f"Failed to create prediction summary: {e}")
            return "Prediction summary generation failed"