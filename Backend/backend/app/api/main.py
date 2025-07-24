from fastapi import APIRouter

from app.api.routes import items, login, private, users, utils, question, data_upload, date_info, realtime_forecast, history, forecast_simple
from app.core.config import settings


api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)
api_router.include_router(data_upload.router, prefix="/data", tags=["data"])  # 添加这行
api_router.include_router(question.router, prefix="/question", tags=["question"])  # 新增
api_router.include_router(date_info.router)  # 日期信息API
api_router.include_router(realtime_forecast.router)  # 实时预测API
api_router.include_router(history.router, prefix="/history", tags=["history"])

if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
