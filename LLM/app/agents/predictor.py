"""
TFT预测智能体
基于现有TFT预测服务的智能体封装
"""

import asyncio
import pandas as pd
import numpy as np
import json
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import logging

# 添加LLM内部的预测服务路径
prediction_service_path = Path(__file__).parents[2] / "services" / "prediction"
sys.path.append(str(prediction_service_path))

try:
    from iaq_prediction_service import IAQPredictionService
except ImportError as e:
    logging.warning(f"无法导入IAQ预测服务：{e}")
    IAQPredictionService = None

from .base_agent import BaseAgent

logger = logging.getLogger(__name__)

class PredictorAgent(BaseAgent):
    """
    TFT预测智能体
    复用现有的IAQ预测服务进行时间序列预测
    """
    
    def __init__(self, agent_id: str = "predictor"):
        # PredictorAgent不需要model_manager，所以传入None
        super().__init__(agent_id, None)
        self.name = "TFT预测智能体"
        self.agent_id = agent_id  # 确保agent_id属性存在
        
        # 预测服务路径（使用LLM内部副本）
        self.prediction_service_dir = Path(__file__).parents[2] / "services" / "prediction"
        self.model_path = self.prediction_service_dir / "best_multi.ckpt"
        self.params_path = self.prediction_service_dir / "full_denormalization_params.json"
        
        # 初始化预测服务
        self.prediction_service = None
        self._initialize_service()
        
        logger.info(f"✅ {self.name}初始化完成")
    
    async def _initialize_agent(self) -> bool:
        """初始化智能体"""
        try:
            self._initialize_service()
            self.is_initialized = self.prediction_service is not None
            return self.is_initialized
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            self.is_initialized = False
            return False
    
    def _initialize_service(self):
        """初始化TFT预测服务"""
        try:
            if IAQPredictionService is None:
                logger.error("IAQ预测服务未能导入")
                return
                
            if not self.model_path.exists():
                logger.error(f"模型文件不存在：{self.model_path}")
                return
                
            if not self.params_path.exists():
                logger.error(f"参数文件不存在：{self.params_path}")
                return
            
            # 初始化预测服务
            self.prediction_service = IAQPredictionService(
                model_path=str(self.model_path),
                params_path=str(self.params_path)
            )
            
            logger.info("✅ TFT预测服务初始化成功")
            
        except Exception as e:
            logger.error(f"TFT预测服务初始化失败：{e}")
            self.prediction_service = None
    
    async def process_request(self, request) -> Dict[str, Any]:
        """处理智能体请求（BaseAgent抽象方法实现）"""
        try:
            # 将AgentRequest转换为dict格式
            if hasattr(request, 'data'):
                request_data = request.data
            else:
                request_data = request
            
            # 调用实际的处理方法
            result = await self.process(request_data)
            
            # 包装为AgentResponse格式
            return {
                "success": result.get("success", True),
                "data": result,
                "error": result.get("error"),
                "execution_time": 0.5  # 估算执行时间
            }
            
        except Exception as e:
            logger.error(f"处理请求失败: {e}")
            return {
                "success": False,
                "data": None,
                "error": str(e),
                "execution_time": 0.0
            }
    
    async def process(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理预测请求
        
        Args:
            request: 包含数据和预测参数的请求
                - data: DataFrame 或 CSV路径
                - prediction_hours: 预测小时数（默认24）
                - target_variables: 目标变量列表
                
        Returns:
            预测结果字典
        """
        try:
            logger.info(f"🔮 开始处理预测请求")
            
            if self.prediction_service is None:
                return {
                    "success": False,
                    "error": "TFT预测服务未初始化",
                    "predictions": None,
                    "metadata": {
                        "agent_id": self.agent_id,
                        "timestamp": datetime.now().isoformat()
                    }
                }
            
            # 解析请求参数
            data = request.get("data")
            prediction_hours = request.get("prediction_hours", 24)
            target_variables = request.get("target_variables", ["Temp", "CO2", "Humidity", "Occupancy"])
            
            if data is None:
                return {
                    "success": False,
                    "error": "未提供预测数据",
                    "predictions": None,
                    "metadata": {
                        "agent_id": self.agent_id,
                        "timestamp": datetime.now().isoformat()
                    }
                }
            
            # 处理输入数据
            if isinstance(data, str):
                # 如果是文件路径
                input_df = pd.read_csv(data)
            elif isinstance(data, pd.DataFrame):
                # 如果是DataFrame
                input_df = data.copy()
            else:
                return {
                    "success": False,
                    "error": "不支持的数据格式",
                    "predictions": None,
                    "metadata": {
                        "agent_id": self.agent_id,
                        "timestamp": datetime.now().isoformat()
                    }
                }
            
            # 验证数据格式
            required_columns = ["BuildingIdentifier", "SpaceIdentifier", "Level", "Timeslot"]
            for target in target_variables:
                required_columns.append(target)
            
            missing_columns = [col for col in required_columns if col not in input_df.columns]
            if missing_columns:
                return {
                    "success": False,
                    "error": f"缺少必要列：{missing_columns}",
                    "predictions": None,
                    "metadata": {
                        "agent_id": self.agent_id,
                        "timestamp": datetime.now().isoformat()
                    }
                }
            
            # 保存临时文件用于预测服务
            temp_input_path = f"/tmp/temp_input_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            temp_output_path = f"/tmp/temp_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            try:
                input_df.to_csv(temp_input_path, index=False)
                
                # 执行预测
                prediction_results = self.prediction_service.predict(
                    input_csv_path=temp_input_path,
                    output_csv_path=temp_output_path
                )
                
                # 处理预测结果
                processed_results = self._process_prediction_results(
                    prediction_results, 
                    input_df, 
                    target_variables,
                    prediction_hours
                )
                
                # 清理临时文件
                if os.path.exists(temp_input_path):
                    os.remove(temp_input_path)
                if os.path.exists(temp_output_path):
                    os.remove(temp_output_path)
                
                logger.info("✅ 预测处理完成")
                
                return {
                    "success": True,
                    "predictions": processed_results["predictions"],
                    "analysis": processed_results["analysis"],
                    "confidence_intervals": processed_results.get("confidence_intervals"),
                    "metadata": {
                        "agent_id": self.agent_id,
                        "timestamp": datetime.now().isoformat(),
                        "prediction_hours": prediction_hours,
                        "target_variables": target_variables,
                        "rooms_predicted": processed_results["rooms_predicted"],
                        "data_quality": processed_results["data_quality"]
                    }
                }
                
            except Exception as e:
                # 清理临时文件
                for temp_file in [temp_input_path, temp_output_path]:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                raise e
                
        except Exception as e:
            logger.error(f"预测处理失败：{e}")
            return {
                "success": False,
                "error": str(e),
                "predictions": None,
                "metadata": {
                    "agent_id": self.agent_id,
                    "timestamp": datetime.now().isoformat()
                }
            }
    
    def _process_prediction_results(
        self, 
        prediction_df: pd.DataFrame, 
        input_df: pd.DataFrame,
        target_variables: List[str],
        prediction_hours: int
    ) -> Dict[str, Any]:
        """处理和分析预测结果"""
        
        # 确保时间列是datetime类型
        prediction_df['Timeslot'] = pd.to_datetime(prediction_df['Timeslot'])
        input_df['Timeslot'] = pd.to_datetime(input_df['Timeslot'])
        
        # 按房间组织预测结果
        predictions_by_room = {}
        for room in prediction_df['SpaceIdentifier'].unique():
            room_data = prediction_df[prediction_df['SpaceIdentifier'] == room].copy()
            room_data = room_data.sort_values('Timeslot')
            
            predictions_by_room[room] = {
                "predictions": room_data[target_variables].values.tolist(),
                "timestamps": room_data['Timeslot'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
                "building": room_data['BuildingIdentifier'].iloc[0],
                "level": room_data['Level'].iloc[0]
            }
        
        # 计算预测统计分析
        analysis = self._analyze_predictions(prediction_df, input_df, target_variables)
        
        # 估算置信区间（基于历史数据变异性）
        confidence_intervals = self._estimate_confidence_intervals(
            prediction_df, input_df, target_variables
        )
        
        return {
            "predictions": predictions_by_room,
            "analysis": analysis,
            "confidence_intervals": confidence_intervals,
            "rooms_predicted": len(predictions_by_room),
            "data_quality": self._assess_data_quality(input_df)
        }
    
    def _analyze_predictions(
        self, 
        prediction_df: pd.DataFrame, 
        input_df: pd.DataFrame,
        target_variables: List[str]
    ) -> Dict[str, Any]:
        """分析预测结果"""
        
        analysis = {
            "summary": {},
            "trends": {},
            "anomalies": [],
            "insights": []
        }
        
        # 为每个目标变量计算统计摘要
        for variable in target_variables:
            if variable in prediction_df.columns:
                pred_data = prediction_df[variable]
                hist_data = input_df[variable] if variable in input_df.columns else None
                
                var_analysis = {
                    "predicted_mean": float(pred_data.mean()),
                    "predicted_std": float(pred_data.std()),
                    "predicted_min": float(pred_data.min()),
                    "predicted_max": float(pred_data.max())
                }
                
                if hist_data is not None:
                    hist_data = pd.to_numeric(hist_data, errors='coerce').dropna()
                    var_analysis.update({
                        "historical_mean": float(hist_data.mean()),
                        "historical_std": float(hist_data.std()),
                        "trend": "上升" if var_analysis["predicted_mean"] > hist_data.mean() else "下降",
                        "change_percentage": float((var_analysis["predicted_mean"] - hist_data.mean()) / hist_data.mean() * 100)
                    })
                    
                    # 检测异常预测
                    if abs(var_analysis["change_percentage"]) > 20:
                        analysis["anomalies"].append({
                            "variable": variable,
                            "type": "significant_change",
                            "change_percentage": var_analysis["change_percentage"],
                            "description": f"{variable}预测值与历史均值相差{abs(var_analysis['change_percentage']):.1f}%"
                        })
                
                analysis["summary"][variable] = var_analysis
        
        # 生成洞察
        insights = self._generate_prediction_insights(analysis["summary"], target_variables)
        analysis["insights"] = insights
        
        return analysis
    
    def _estimate_confidence_intervals(
        self, 
        prediction_df: pd.DataFrame, 
        input_df: pd.DataFrame,
        target_variables: List[str],
        confidence_level: float = 0.95
    ) -> Dict[str, Dict[str, List[float]]]:
        """估算预测的置信区间"""
        
        confidence_intervals = {}
        z_score = 1.96  # 95%置信区间
        
        for variable in target_variables:
            if variable in prediction_df.columns and variable in input_df.columns:
                # 计算历史数据的标准差作为不确定性估计
                hist_data = pd.to_numeric(input_df[variable], errors='coerce').dropna()
                hist_std = hist_data.std()
                
                pred_values = prediction_df[variable].values
                
                # 估算置信区间
                lower_bound = (pred_values - z_score * hist_std).tolist()
                upper_bound = (pred_values + z_score * hist_std).tolist()
                
                confidence_intervals[variable] = {
                    "lower": lower_bound,
                    "upper": upper_bound,
                    "confidence_level": confidence_level
                }
        
        return confidence_intervals
    
    def _generate_prediction_insights(
        self, 
        summary: Dict[str, Any], 
        target_variables: List[str]
    ) -> List[str]:
        """生成预测洞察"""
        
        insights = []
        
        for variable in target_variables:
            if variable in summary:
                var_data = summary[variable]
                
                # 温度洞察
                if variable == "Temp":
                    if "predicted_mean" in var_data:
                        temp_mean = var_data["predicted_mean"]
                        if temp_mean < 18:
                            insights.append(f"温度预测偏低（{temp_mean:.1f}°C），可能需要增加供暖")
                        elif temp_mean > 26:
                            insights.append(f"温度预测偏高（{temp_mean:.1f}°C），可能需要增加制冷")
                        else:
                            insights.append(f"温度预测在舒适范围内（{temp_mean:.1f}°C）")
                
                # CO2洞察
                elif variable == "CO2":
                    if "predicted_mean" in var_data:
                        co2_mean = var_data["predicted_mean"]
                        if co2_mean > 1000:
                            insights.append(f"CO2浓度预测较高（{co2_mean:.0f}ppm），建议增加通风")
                        elif co2_mean < 400:
                            insights.append(f"CO2浓度预测很低（{co2_mean:.0f}ppm），通风充足")
                        else:
                            insights.append(f"CO2浓度预测正常（{co2_mean:.0f}ppm）")
                
                # 湿度洞察
                elif variable == "Humidity":
                    if "predicted_mean" in var_data:
                        hum_mean = var_data["predicted_mean"]
                        if hum_mean > 70:
                            insights.append(f"湿度预测偏高（{hum_mean:.1f}%），可能影响舒适度")
                        elif hum_mean < 30:
                            insights.append(f"湿度预测偏低（{hum_mean:.1f}%），空气较干燥")
                        else:
                            insights.append(f"湿度预测适中（{hum_mean:.1f}%）")
                
                # 趋势洞察
                if "change_percentage" in var_data:
                    change = var_data["change_percentage"]
                    if abs(change) > 10:
                        direction = "上升" if change > 0 else "下降"
                        insights.append(f"{variable}预计{direction}{abs(change):.1f}%，需要关注")
        
        return insights
    
    def _assess_data_quality(self, input_df: pd.DataFrame) -> Dict[str, Any]:
        """评估输入数据质量"""
        
        quality_assessment = {
            "total_records": len(input_df),
            "missing_data_percentage": {},
            "data_completeness": 0.0,
            "time_range": {},
            "rooms_count": 0
        }
        
        # 检查缺失数据
        for col in input_df.columns:
            missing_count = input_df[col].isnull().sum()
            missing_percentage = (missing_count / len(input_df)) * 100
            quality_assessment["missing_data_percentage"][col] = missing_percentage
        
        # 计算整体数据完整性
        overall_completeness = 100 - np.mean(list(quality_assessment["missing_data_percentage"].values()))
        quality_assessment["data_completeness"] = max(0.0, overall_completeness)
        
        # 时间范围分析
        if "Timeslot" in input_df.columns:
            time_data = pd.to_datetime(input_df["Timeslot"], errors='coerce').dropna()
            if len(time_data) > 0:
                quality_assessment["time_range"] = {
                    "start": time_data.min().isoformat(),
                    "end": time_data.max().isoformat(),
                    "duration_hours": (time_data.max() - time_data.min()).total_seconds() / 3600
                }
        
        # 房间数量
        if "SpaceIdentifier" in input_df.columns:
            quality_assessment["rooms_count"] = input_df["SpaceIdentifier"].nunique()
        
        return quality_assessment
    
    async def get_capabilities(self) -> Dict[str, Any]:
        """返回智能体能力描述"""
        return {
            "name": self.name,
            "description": "基于TFT（Temporal Fusion Transformer）的时间序列预测智能体",
            "capabilities": [
                "多变量时间序列预测",
                "IAQ参数预测（温度、CO2、湿度、占用率）",
                "预测结果分析和洞察生成",
                "置信区间估算",
                "数据质量评估",
                "异常检测和预警"
            ],
            "input_format": {
                "data": "DataFrame或CSV文件路径",
                "prediction_hours": "预测时长（小时）",
                "target_variables": "目标变量列表"
            },
            "output_format": {
                "predictions": "按房间组织的预测结果",
                "analysis": "预测统计分析",
                "confidence_intervals": "置信区间",
                "metadata": "预测元数据"
            },
            "service_status": "可用" if self.prediction_service is not None else "不可用",
            "model_info": {
                "model_path": str(self.model_path),
                "params_path": str(self.params_path),
                "available": self.model_path.exists() and self.params_path.exists()
            }
        }