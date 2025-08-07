"""
数据分析API端点
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, List, Any
from pydantic import BaseModel

from app.services.insight_engine import InsightEngine

router = APIRouter()

class AnalysisRequest(BaseModel):
    data: Dict[str, List[float]]
    
class AnalysisResponse(BaseModel):
    insights: List[Dict[str, Any]]
    status: str

def get_insight_engine() -> InsightEngine:
    return InsightEngine()

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_data(
    request: AnalysisRequest,
    engine: InsightEngine = Depends(get_insight_engine)
):
    """分析环境数据"""
    try:
        insights = await engine.generate_deep_insights(request.data)
        
        insight_dicts = []
        for insight in insights:
            insight_dicts.append({
                "type": insight.type,
                "title": insight.title,
                "insight": insight.insight,
                "confidence": insight.confidence_score,
                "recommendations": insight.recommendations
            })
        
        return AnalysisResponse(
            insights=insight_dicts,
            status="success"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """分析服务健康检查"""
    return {"status": "healthy", "service": "analysis"}