"""
DeepSeek IAQ Insight Analyzer - Main FastAPI Application
高级建筑环境数据分析服务，集成 QLoRA 微调模型和 RAG 知识库
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
import uvicorn

from app.services.model_manager import ModelManager
from app.services.insight_engine import InsightEngine
from app.api import analysis

# 全局组件
model_manager: Optional[ModelManager] = None
insight_engine: Optional[InsightEngine] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    await startup_event()
    yield
    # 关闭时清理
    await shutdown_event()


async def startup_event():
    """应用启动事件"""
    global model_manager, insight_engine
    
    logger = logging.getLogger("uvicorn")
    logger.info("🚀 Starting DeepSeek IAQ Insight Analyzer...")
    
    try:
        # 初始化模型管理器
        logger.info("🤖 Initializing model manager...")
        model_manager = ModelManager()
        
        # 初始化洞察引擎
        logger.info("🧠 Initializing insight engine...")
        insight_engine = InsightEngine()
        
        # 检查 Ollama 连接
        if await model_manager.check_ollama_connection():
            logger.info("✅ Ollama connection successful")
        else:
            logger.warning("⚠️ Ollama not available - model features will be limited")
        
        logger.info("🎉 Application startup completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise


async def shutdown_event():
    """应用关闭事件"""
    logger = logging.getLogger("uvicorn")
    logger.info("🛑 Shutting down DeepSeek IAQ Insight Analyzer...")
    
    # 清理资源
    if model_manager:
        await model_manager.cleanup()
    
    logger.info("👋 Shutdown completed")


# 创建 FastAPI 应用
app = FastAPI(
    title="Intelligent Multi-Agent Data Analysis System",
    version="2.0.0",
    description="""Advanced multi-agent data analysis system with AI-powered collaboration.
    
🤖 **Multi-Agent Architecture**:
    - 🗂️ **DataManager Agent**: File upload, processing, and management
    - 🧠 **Analyst Agent**: Intelligent data analysis and insights generation  
    - 📊 **Visualizer Agent**: Automatic chart creation and visualization
    - 🎯 **Coordinator**: Multi-agent collaboration and workflow management

🚀 **Core Features**:
    - 📤 Flexible CSV file upload and processing
    - 🔍 Intent-driven data analysis 
    - 📈 Automatic visualization selection and generation
    - 💬 Conversational data exploration
    - 🔗 OpenAI-compatible chat completions API
    - 📋 Comprehensive analysis reporting

🛠️ **Technical Stack**:
    - FastAPI + Pydantic for robust API framework
    - LangChain integration for agent coordination
    - DeepSeek R1 integration for intelligent reasoning
    - matplotlib/seaborn for publication-quality charts
    - Persistent file and conversation management
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 暂时允许所有源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(analysis.router, prefix="/api/analysis", tags=["Analysis"])

# 注册智能分析路由
from app.api import intelligent_analysis
app.include_router(intelligent_analysis.router, prefix="/api", tags=["Intelligent Analysis"])
app.include_router(intelligent_analysis.router, prefix="/v1", tags=["OpenAI Compatible"])
app.include_router(intelligent_analysis.router, prefix="", tags=["System"])

# 依赖注入函数
def get_model_manager() -> ModelManager:
    """获取模型管理器"""
    if model_manager is None:
        raise HTTPException(status_code=503, detail="Model manager not initialized")
    return model_manager


def get_insight_engine() -> InsightEngine:
    """获取洞察引擎"""
    if insight_engine is None:
        raise HTTPException(status_code=503, detail="Insight engine not initialized")
    return insight_engine


# 基础端点
@app.get("/", response_class=JSONResponse)
async def root():
    """根端点"""
    return {
        "service": "Intelligent Multi-Agent Data Analysis System",
        "version": "2.0.0",
        "status": "operational",
        "architecture": "Multi-Agent Collaboration Framework",
        "agents": [
            "DataManager - File processing and management",
            "Analyst - Intelligent data analysis and insights", 
            "Visualizer - Automatic chart generation",
            "Coordinator - Multi-agent workflow management"
        ],
        "features": [
            "🤖 Multi-Agent Collaboration",
            "📤 Flexible CSV Upload",
            "🧠 Intent-Driven Analysis",
            "📊 Auto Visualization",
            "💬 Conversational Interface",
            "🔗 OpenAI Compatible API"
        ],
        "api_endpoints": {
            "file_upload": "POST /api/files/upload",
            "intelligent_analysis": "POST /api/analysis/intelligent",
            "chat_completions": "POST /v1/chat/completions",
            "system_status": "GET /system/status",
            "health_check": "GET /health",
            "documentation": "GET /docs"
        }
    }


@app.get("/health", response_class=JSONResponse)
async def health_check():
    """健康检查端点"""
    health_status = {
        "status": "healthy",
        "timestamp": str(asyncio.get_event_loop().time()),
        "components": {
            "api": "operational",
            "model_manager": "unknown",
            "insight_engine": "unknown"
        }
    }
    
    try:
        # 检查组件状态
        if model_manager:
            health_status["components"]["model_manager"] = "operational"
        
        if insight_engine:
            health_status["components"]["insight_engine"] = "operational"
            
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["error"] = str(e)
    
    return health_status


@app.get("/models", response_class=JSONResponse)
async def list_models(manager: ModelManager = Depends(get_model_manager)):
    """列出可用模型"""
    try:
        models = await manager.list_available_models()
        return {
            "models": models,
            "total_count": len(models)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list models: {e}")


# 异常处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "message": exc.detail,
                "type": "http_exception",
                "code": exc.status_code
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": "Internal server error",
                "type": "internal_error",
                "code": 500
            }
        }
    )


if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 启动服务
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8002,
        reload=True
    )