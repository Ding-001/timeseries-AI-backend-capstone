"""
Intelligent Analysis API Routes
智能分析API路由 - 集成多智能体协作框架
"""

import asyncio
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Depends, File, UploadFile
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
import uuid
from datetime import datetime

from app.agents.coordinator import MultiAgentCoordinator, AgentRequest
from app.services.model_manager import ModelManager


# 请求模型
class FileUploadRequest(BaseModel):
    csv_content: str
    filename: str
    user_id: Optional[str] = "default_user"


class IntelligentAnalysisRequest(BaseModel):
    file_id: Optional[str] = None
    question: str
    include_visualization: bool = True
    user_id: Optional[str] = "default_user"


class ChatCompletionMessage(BaseModel):
    role: str  # 'user', 'assistant', 'system'
    content: str


class ChatCompletionRequest(BaseModel):
    messages: List[ChatCompletionMessage]
    file_id: Optional[str] = None
    max_tokens: Optional[int] = 1000
    temperature: Optional[float] = 0.7


# 全局协调器实例
coordinator: Optional[MultiAgentCoordinator] = None


async def get_coordinator() -> MultiAgentCoordinator:
    """获取多智能体协调器实例"""
    global coordinator
    if coordinator is None:
        model_manager = ModelManager()
        coordinator = MultiAgentCoordinator(model_manager)
        await coordinator.initialize()
    return coordinator


# 创建路由器
router = APIRouter()


@router.post("/files/upload")
async def upload_file(
    request: FileUploadRequest,
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """
    文件上传API - 按需求文档设计
    POST /api/files/upload
    """
    try:
        # 使用数据管理智能体处理文件上传
        upload_request = AgentRequest(
            request_id=str(uuid.uuid4()),
            user_id=request.user_id,
            request_type="upload_csv",
            data={
                "file_content": request.csv_content,
                "filename": request.filename,
                "user_id": request.user_id
            }
        )
        
        response = await coord.data_manager.process_request(upload_request)
        
        if response.success:
            return {
                "success": True,
                "file_id": response.data.get("file_id"),
                "filename": response.data.get("filename"),
                "summary": response.data.get("data_summary"),
                "message": "File uploaded and processed successfully",
                "execution_time": response.execution_time
            }
        else:
            raise HTTPException(status_code=400, detail=response.error)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")


@router.get("/files/list")
async def list_files(
    user_id: str = "default_user",
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """列出用户文件"""
    try:
        list_request = AgentRequest(
            request_id=str(uuid.uuid4()),
            user_id=user_id,
            request_type="list_user_files",
            data={"user_id": user_id}
        )
        
        response = await coord.data_manager.process_request(list_request)
        
        if response.success:
            return {
                "files": response.data,
                "total_count": len(response.data),
                "user_id": user_id
            }
        else:
            raise HTTPException(status_code=400, detail=response.error)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list files: {str(e)}")


@router.post("/analysis/intelligent")
async def intelligent_analysis(
    request: IntelligentAnalysisRequest,
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """
    智能分析API - 按需求文档设计
    POST /api/analysis/intelligent
    """
    try:
        if not request.file_id:
            raise HTTPException(status_code=400, detail="file_id is required")
        
        # 使用多智能体协作进行分析
        analysis_request = AgentRequest(
            request_id=str(uuid.uuid4()),
            user_id=request.user_id,
            request_type="analyze_file",
            data={
                "file_id": request.file_id,
                "question": request.question,
                "include_visualization": request.include_visualization,
                "user_id": request.user_id
            }
        )
        
        response = await coord.process_request(analysis_request)
        
        if response.success:
            result = response.data
            
            return {
                "success": True,
                "request_id": result.get("request_id"),
                "analysis": {
                    "intent": result.get("analysis", {}).get("intent"),
                    "strategy": result.get("analysis", {}).get("strategy"),
                    "insights": result.get("analysis", {}).get("insights", []),
                    "summary": result.get("analysis", {}).get("summary")
                },
                "visualization": {
                    "chart_type": result.get("visualization", {}).get("selected_chart"),
                    "chart_path": result.get("visualization", {}).get("visualization", {}).get("chart_path"),
                    "description": result.get("visualization", {}).get("visualization", {}).get("description")
                } if result.get("visualization") else None,
                "execution_log": result.get("execution_log", []),
                "total_execution_time": result.get("total_execution_time"),
                "summary": result.get("summary")
            }
        else:
            raise HTTPException(status_code=400, detail=response.error)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/v1/chat/completions")
async def chat_completions(
    request: ChatCompletionRequest,
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """
    OpenAI兼容的聊天补全API - 按需求文档设计
    POST /v1/chat/completions
    """
    try:
        # 提取最后一条用户消息
        user_message = None
        for message in reversed(request.messages):
            if message.role == "user":
                user_message = message.content
                break
        
        if not user_message:
            raise HTTPException(status_code=400, detail="No user message found")
        
        # 使用多智能体协作进行对话分析
        chat_request = AgentRequest(
            request_id=str(uuid.uuid4()),
            user_id="chat_user",
            request_type="chat_with_data",
            data={
                "message": user_message,
                "file_id": request.file_id,
                "messages": [{"role": m.role, "content": m.content} for m in request.messages],
                "user_id": "chat_user"
            }
        )
        
        response = await coord.process_request(chat_request)
        
        if response.success:
            result = response.data
            assistant_response = result.get("response", "I'm unable to provide a response at this time.")
            
            # OpenAI兼容格式
            return {
                "id": f"chatcmpl-{result.get('request_id', str(uuid.uuid4()))}",
                "object": "chat.completion",
                "created": int(datetime.now().timestamp()),
                "model": "intelligent-analysis-system",
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": assistant_response
                    },
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": len(user_message.split()),
                    "completion_tokens": len(assistant_response.split()), 
                    "total_tokens": len(user_message.split()) + len(assistant_response.split())
                },
                "system_info": {
                    "execution_time": result.get("total_execution_time"),
                    "agents_used": len(result.get("execution_log", [])),
                    "analysis_type": result.get("intent", {}).get("analysis_type", "chat")
                }
            }
        else:
            raise HTTPException(status_code=400, detail=response.error)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat completion failed: {str(e)}")


@router.get("/charts/{chart_filename}")
async def get_chart(
    chart_filename: str,
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """获取生成的图表文件"""
    try:
        chart_path = coord.visualizer.charts_path / chart_filename
        
        if not chart_path.exists():
            raise HTTPException(status_code=404, detail="Chart not found")
        
        return FileResponse(
            path=str(chart_path),
            media_type="image/png",
            filename=chart_filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve chart: {str(e)}")


@router.get("/system/status")
async def system_status(
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """
    增强的系统状态检查 - 按需求文档设计
    包含多智能体协作状态
    """
    try:
        # 获取协调器健康状态
        health = await coord.health_check()
        
        # 获取协作统计
        stats = await coord.get_collaboration_stats()
        
        return {
            "status": "healthy" if health["is_initialized"] else "degraded",
            "timestamp": datetime.now().isoformat(),
            "services": {
                "coordinator": health["is_initialized"],
                "model_manager": health["model_loaded"],
                "agents": {
                    agent_name: agent_health.get("is_initialized", False)
                    for agent_name, agent_health in health.get("sub_agents", {}).items()
                }
            },
            "system_info": {
                "current_model": "intelligent-multi-agent-system",
                "agents_ready": f"{sum(1 for status in stats['agents_status'].values() if status)}/3",
                "total_collaborations": stats["total_collaborations"],
                "average_execution_time": f"{stats['average_execution_time']:.3f}s"
            },
            "capabilities": health.get("capabilities", []),
            "collaboration_stats": stats
        }
        
    except Exception as e:
        return {
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


@router.get("/system/agents")
async def list_agents(
    coord: MultiAgentCoordinator = Depends(get_coordinator)
):
    """列出所有智能体状态"""
    try:
        health = await coord.health_check()
        
        agents_info = []
        for agent_name, agent_health in health.get("sub_agents", {}).items():
            agents_info.append({
                "name": agent_name,
                "initialized": agent_health.get("is_initialized", False),
                "capabilities": agent_health.get("capabilities", []),
                "agent_type": agent_health.get("agent_name", agent_name)
            })
        
        return {
            "agents": agents_info,
            "total_agents": len(agents_info),
            "ready_agents": sum(1 for agent in agents_info if agent["initialized"])
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list agents: {str(e)}")


# 健康检查端点(简化版，兼容现有系统)
@router.get("/health")
async def health_check():
    """简化健康检查端点"""
    try:
        coord = await get_coordinator()
        health = await coord.health_check()
        
        return {
            "status": "healthy" if health["is_initialized"] else "degraded",
            "timestamp": datetime.now().isoformat(),
            "agents_ready": sum(1 for agent_health in health.get("sub_agents", {}).values() 
                              if agent_health.get("is_initialized", False))
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }
        )