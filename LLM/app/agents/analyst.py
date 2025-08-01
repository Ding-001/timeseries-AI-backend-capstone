"""
Analyst Agent - 分析师智能体
负责理解用户分析意图、制定分析策略、执行分析并生成洞察报告
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from datetime import datetime
import pandas as pd
import numpy as np

from .base_agent import BaseAgent, AgentRequest, AgentResponse
from app.services.model_manager import ModelManager
from rag.vector_store import IAQKnowledgeVectorStore


@dataclass
class AnalysisStrategy:
    """分析策略数据结构"""
    intent_type: str  # 分析意图类型
    analysis_steps: List[str]  # 分析步骤
    required_data: List[str]  # 需要的数据字段
    visualization_suggestions: List[str]  # 可视化建议
    confidence: float  # 策略置信度


@dataclass
class InsightResult:
    """洞察结果数据结构"""
    type: str
    title: str
    insight: str
    confidence: float
    recommendations: List[str]
    supporting_data: Optional[Dict[str, Any]] = None


class AnalystAgent(BaseAgent):
    """
    分析师智能体
    
    核心职责：
    1. 理解用户分析意图
    2. 制定分析策略
    3. 执行数据分析
    4. 生成洞察报告
    5. 利用IAQ知识库增强分析
    """
    
    def __init__(self, model_manager: ModelManager, rag_store_path: Optional[str] = None):
        super().__init__("Analyst", model_manager)
        self.analysis_templates = {}
        self.domain_knowledge = {}
        self.iaq_knowledge_store = None
        self.rag_store_path = rag_store_path
        
    async def _initialize_agent(self):
        """初始化分析师智能体"""
        # 加载分析模板
        await self._load_analysis_templates()
        
        # 加载领域知识
        await self._load_domain_knowledge()
        
        # 初始化IAQ知识库
        await self._initialize_iaq_knowledge_store()
        
        # 设置能力列表
        self.capabilities = [
            "intent_understanding",
            "strategy_planning", 
            "data_analysis",
            "insight_generation",
            "report_creation",
            "iaq_knowledge_retrieval",
            "compliance_checking"
        ]
        
        self.logger.info("Analyst Agent initialized with analysis and IAQ knowledge capabilities")
    
    async def process_request(self, request: AgentRequest) -> AgentResponse:
        """处理分析请求"""
        try:
            if request.request_type == "analyze_data":
                result, exec_time = await self._measure_execution_time(
                    self._analyze_data_request, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "clarify_intent":
                result, exec_time = await self._measure_execution_time(
                    self._clarify_user_intent, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "generate_insights":
                result, exec_time = await self._measure_execution_time(
                    self._generate_insights, request.data
                )
                return self._create_success_response(result, exec_time)
                
            else:
                return self._create_error_response(f"Unsupported request type: {request.request_type}")
                
        except Exception as e:
            self.logger.error(f"Error processing analyst request: {e}")
            return self._create_error_response(str(e))
    
    def get_capabilities(self) -> List[str]:
        """返回分析师智能体能力列表"""
        return self.capabilities
    
    async def _analyze_data_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """完整的数据分析流程（增强版：集成IAQ知识）"""
        # 1. 理解用户意图
        intent = await self._clarify_user_intent(data)
        
        # 2. 制定分析策略
        strategy = await self._design_analysis_strategy(intent, data)
        
        # 3. 执行分析步骤
        analysis_results = await self._execute_analysis_steps(strategy, data)
        
        # 4. 检索相关IAQ知识
        relevant_knowledge = await self._retrieve_iaq_knowledge(intent, analysis_results)
        
        # 5. 生成增强的洞察
        insights = await self._generate_enhanced_insights(analysis_results, relevant_knowledge)
        
        # 6. 检查IAQ合规性
        compliance_results = await self._check_iaq_compliance(analysis_results)
        
        return {
            "intent": intent,
            "strategy": strategy.__dict__,
            "analysis_results": analysis_results,
            "insights": [insight.__dict__ for insight in insights],
            "compliance": compliance_results,
            "knowledge_references": relevant_knowledge,
            "summary": await self._create_analysis_summary(insights)
        }
    
    async def _clarify_user_intent(self, data: Dict[str, Any]) -> Dict[str, str]:
        """理解用户分析意图"""
        user_question = data.get("question", "")
        data_info = data.get("data_info", {})
        
        # 构建意图分析提示
        intent_prompt = f"""
作为数据分析专家，请分析用户的分析意图：

用户问题: {user_question}
数据信息: {json.dumps(data_info, indent=2)}

请识别：
1. 分析类型 (趋势分析、异常检测、相关性分析、预测分析等)
2. 关注重点 (具体指标、时间范围、对比维度等)
3. 期望输出 (统计数字、图表类型、建议等)

以JSON格式返回：
{{
    "analysis_type": "分析类型",
    "focus_areas": ["关注点1", "关注点2"],
    "expected_output": "期望输出类型",
    "complexity": "简单/中等/复杂"
}}
"""
        
        # 使用LLM分析意图
        response = await self.generate_llm_response(
            prompt=intent_prompt,
            system_message="你是专业的数据分析师，擅长理解用户的分析需求。",
            temperature=0.3
        )
        
        try:
            intent = json.loads(response) if response else {}
        except:
            # 如果LLM返回格式不正确，使用规则基础分析
            intent = await self._rule_based_intent_analysis(user_question, data_info)
        
        return intent
    
    async def _design_analysis_strategy(self, intent: Dict[str, str], data: Dict[str, Any]) -> AnalysisStrategy:
        """制定分析策略"""
        analysis_type = intent.get("analysis_type", "descriptive")
        data_columns = data.get("data_info", {}).get("columns", [])
        
        # Strategy planning based on analysis type
        if "trend" in analysis_type.lower() or "time" in analysis_type:
            strategy = AnalysisStrategy(
                intent_type="trend_analysis",
                analysis_steps=[
                    "Time Series Data Extraction",
                    "Trend Calculation and Smoothing", 
                    "Seasonality Analysis",
                    "Anomaly Point Identification"
                ],
                required_data=["timestamp"] + [col for col in data_columns if col != "timestamp"],
                visualization_suggestions=["line_chart", "trend_analysis"],
                confidence=0.8
            )
        elif "correlation" in analysis_type.lower() or "correlation" in analysis_type:
            strategy = AnalysisStrategy(
                intent_type="correlation_analysis",
                analysis_steps=[
                    "Numerical Variable Identification",
                    "Correlation Matrix Calculation",
                    "Significance Testing",
                    "Correlation Interpretation"
                ],
                required_data=[col for col in data_columns if col != "timestamp"],
                visualization_suggestions=["correlation_matrix", "scatter_plots"],
                confidence=0.85
            )
        else:
            # Default descriptive analysis
            strategy = AnalysisStrategy(
                intent_type="descriptive_analysis",
                analysis_steps=[
                    "Data Overview Statistics",
                    "Distribution Analysis",
                    "Outlier Detection",
                    "Key Metrics Extraction"
                ],
                required_data=data_columns,
                visualization_suggestions=["summary_stats", "distribution_plots"],
                confidence=0.7
            )
        
        return strategy
    
    async def _execute_analysis_steps(self, strategy: AnalysisStrategy, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行分析步骤（增强版：包含模式检测）"""
        results = {}
        data_content = data.get("data_content", {})
        
        try:
            # 执行基础分析
            if strategy.intent_type == "trend_analysis":
                results = await self._execute_trend_analysis(data_content)
            elif strategy.intent_type == "correlation_analysis":
                results = await self._execute_correlation_analysis(data_content)
            else:
                results = await self._execute_descriptive_analysis(data_content)
            
            # 添加IAQ模式检测
            patterns = await self._detect_iaq_patterns(data_content)
            results["patterns"] = patterns
            
            # 添加异常得分
            if patterns.get("anomaly_patterns"):
                results["anomaly_score"] = len(patterns["anomaly_patterns"]) / len(self.domain_knowledge["iaq_metrics"])
                
        except Exception as e:
            self.logger.error(f"Analysis execution failed: {e}")
            results = {"error": str(e)}
        
        return results
    
    async def _generate_insights(self, analysis_results: Dict[str, Any]) -> List[InsightResult]:
        """生成分析洞察（增强版：包含模式洞察）"""
        insights = []
        
        # 基于统计结果生成洞察
        if "statistics" in analysis_results:
            stats = analysis_results["statistics"]
            for metric, values in stats.items():
                if isinstance(values, dict) and "mean" in values:
                    insight = await self._generate_statistical_insight(metric, values)
                    if insight:
                        insights.append(insight)
        
        # 基于相关性生成洞察
        if "correlations" in analysis_results:
            corr_insight = await self._generate_correlation_insight(analysis_results["correlations"])
            if corr_insight:
                insights.append(corr_insight)
        
        # 基于趋势生成洞察
        if "trends" in analysis_results:
            trend_insight = await self._generate_trend_insight(analysis_results["trends"])
            if trend_insight:
                insights.append(trend_insight)
        
        # 基于模式生成洞察
        if "patterns" in analysis_results:
            pattern_insights = await self._generate_pattern_insights(analysis_results["patterns"])
            insights.extend(pattern_insights)
        
        # 基于异常生成洞察
        if "anomaly_score" in analysis_results and analysis_results["anomaly_score"] > 0:
            anomaly_insight = await self._generate_anomaly_insight(
                analysis_results.get("patterns", {}).get("anomaly_patterns", []),
                analysis_results["anomaly_score"]
            )
            if anomaly_insight:
                insights.append(anomaly_insight)
        
        return insights
    
    async def _generate_statistical_insight(self, metric: str, stats: Dict[str, float]) -> Optional[InsightResult]:
        """生成统计洞察"""
        mean_val = stats.get("mean", 0)
        std_val = stats.get("std", 0)
        
        # 简单的洞察生成逻辑
        if metric == "temperature":
            if 20 <= mean_val <= 26:
                return InsightResult(
                    type="temperature_analysis",
                    title="Temperature Within Range",
                    insight=f"Average temperature of {mean_val:.1f}°C is within acceptable comfort range.",
                    confidence=0.9,
                    recommendations=["Continue monitoring for optimal performance"],
                    supporting_data=stats
                )
        elif metric == "co2":
            if mean_val < 1000:
                return InsightResult(
                    type="air_quality_analysis", 
                    title="Good Air Quality",
                    insight=f"Average CO2 level of {mean_val:.0f} ppm is within acceptable range.",
                    confidence=0.8,
                    recommendations=["Continue monitoring air quality trends"],
                    supporting_data=stats
                )
        
        return None
    
    async def _generate_correlation_insight(self, correlations: Dict[str, Any]) -> Optional[InsightResult]:
        """生成相关性洞察"""
        # 找出最强的相关性
        max_corr = 0
        max_pair = None
        
        for pair, corr_val in correlations.items():
            if abs(corr_val) > abs(max_corr):
                max_corr = corr_val
                max_pair = pair
        
        if max_pair and abs(max_corr) > 0.5:
            return InsightResult(
                type="correlation_analysis",
                title="Strong Correlation Found",
                insight=f"Strong correlation ({max_corr:.2f}) detected between {max_pair}.",
                confidence=0.85,
                recommendations=["Investigate causal relationship", "Monitor these metrics together"],
                supporting_data={"correlation": max_corr, "variables": max_pair}
            )
        
        return None
    
    async def _generate_trend_insight(self, trends: Dict[str, Any]) -> Optional[InsightResult]:
        """生成趋势洞察"""
        # 简化的趋势分析
        return InsightResult(
            type="trend_analysis",
            title="Trend Pattern Detected",
            insight="Temporal patterns identified in the data.",
            confidence=0.7,
            recommendations=["Continue trend monitoring", "Plan for seasonal variations"],
            supporting_data=trends
        )
    
    async def _execute_descriptive_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行描述性分析"""
        results = {"statistics": {}}
        
        for key, values in data.items():
            if isinstance(values, list) and all(isinstance(v, (int, float)) for v in values):
                results["statistics"][key] = {
                    "mean": np.mean(values),
                    "std": np.std(values),
                    "min": np.min(values),
                    "max": np.max(values),
                    "count": len(values)
                }
        
        return results
    
    async def _execute_correlation_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行相关性分析"""
        results = {"correlations": {}}
        
        # 简化的相关性分析
        numeric_data = {k: v for k, v in data.items() 
                       if isinstance(v, list) and all(isinstance(x, (int, float)) for x in v)}
        
        keys = list(numeric_data.keys())
        for i, key1 in enumerate(keys):
            for key2 in keys[i+1:]:
                if len(numeric_data[key1]) == len(numeric_data[key2]):
                    corr = np.corrcoef(numeric_data[key1], numeric_data[key2])[0, 1]
                    results["correlations"][f"{key1}_{key2}"] = corr
        
        return results
    
    async def _execute_trend_analysis(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """执行趋势分析"""
        results = {"trends": {}}
        
        # 简化的趋势分析
        for key, values in data.items():
            if isinstance(values, list) and all(isinstance(v, (int, float)) for v in values):
                if len(values) > 2:
                    # 简单线性趋势
                    x = np.arange(len(values))
                    slope = np.polyfit(x, values, 1)[0]
                    results["trends"][key] = {
                        "slope": slope,
                        "direction": "increasing" if slope > 0 else "decreasing" if slope < 0 else "stable"
                    }
        
        return results
    
    async def _create_analysis_summary(self, insights: List[InsightResult]) -> str:
        """创建分析摘要"""
        if not insights:
            return "No significant insights found in the data."
        
        summary = f"Analysis completed with {len(insights)} key insights:\n\n"
        for i, insight in enumerate(insights, 1):
            summary += f"{i}. **{insight.title}**: {insight.insight}\n"
        
        return summary
    
    async def _rule_based_intent_analysis(self, question: str, data_info: Dict) -> Dict[str, str]:
        """基于规则的意图分析 (LLM不可用时的后备方案)"""
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["trend", "time", "change", "over"]):
            return {
                "analysis_type": "trend_analysis",
                "focus_areas": ["temporal_patterns"],
                "expected_output": "time_series_chart",
                "complexity": "medium"
            }
        elif any(word in question_lower for word in ["correlation", "relationship", "related"]):
            return {
                "analysis_type": "correlation_analysis", 
                "focus_areas": ["variable_relationships"],
                "expected_output": "correlation_matrix",
                "complexity": "medium"
            }
        else:
            return {
                "analysis_type": "descriptive_analysis",
                "focus_areas": ["basic_statistics"],
                "expected_output": "summary_report", 
                "complexity": "simple"
            }
    
    async def _load_analysis_templates(self):
        """加载分析模板"""
        # 这里可以从文件或数据库加载预定义的分析模板
        self.analysis_templates = {
            "environmental_analysis": {
                "metrics": ["temperature", "humidity", "co2", "occupancy"],
                "thresholds": {
                    "temperature": {"min": 18, "max": 26},
                    "humidity": {"min": 30, "max": 70},
                    "co2": {"max": 1000}
                }
            }
        }
    
    async def _load_domain_knowledge(self):
        """加载IAQ领域知识"""
        self.domain_knowledge = {
            "iaq_metrics": {
                "temperature": {"ideal_range": [20, 26], "unit": "°C", "ashrae_55": True},
                "humidity": {"ideal_range": [30, 60], "unit": "%", "ashrae_55": True},
                "co2": {"ideal_range": [0, 1000], "unit": "ppm", "ashrae_62.1": True},
                "pm25": {"ideal_range": [0, 35], "unit": "μg/m³", "who_guideline": True},
                "voc": {"ideal_range": [0, 500], "unit": "ppb", "well_standard": True}
            },
            "ashrae_standards": {
                "62.1": "Ventilation for Acceptable Indoor Air Quality",
                "55": "Thermal Environmental Conditions for Human Occupancy"
            },
            "australian_standards": {
                "AS_1668.2": "Mechanical ventilation in buildings",
                "NABERS": "National Australian Built Environment Rating System"
            }
        }
    
    async def _initialize_iaq_knowledge_store(self):
        """初始化IAQ知识库"""
        try:
            self.iaq_knowledge_store = IAQKnowledgeVectorStore(self.rag_store_path)
            self.logger.info("IAQ Knowledge Store initialized successfully")
        except Exception as e:
            self.logger.warning(f"Failed to initialize IAQ Knowledge Store: {e}")
            self.iaq_knowledge_store = None
    
    async def _retrieve_iaq_knowledge(self, intent: Dict[str, str], analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """检索相关的IAQ知识"""
        if not self.iaq_knowledge_store:
            return []
        
        try:
            # 构建查询上下文
            context = {
                "intent_type": intent.get("type", "general"),
                "data_type": intent.get("data_type", "unknown"),
                "has_anomaly": self._has_anomaly(analysis_results),
                "australian_building": True  # 默认澳洲建筑
            }
            
            # 构建查询字符串
            query_parts = []
            if "temperature" in analysis_results.get("statistics", {}):
                query_parts.append("temperature comfort thermal conditions")
            if "co2" in analysis_results.get("statistics", {}):
                query_parts.append("CO2 ventilation air quality")
            if "humidity" in analysis_results.get("statistics", {}):
                query_parts.append("humidity moisture comfort")
            
            query = " ".join(query_parts) or "indoor air quality analysis"
            
            # 检索知识
            knowledge = await self.iaq_knowledge_store.retrieve_insight_knowledge(
                query=query,
                context=context,
                top_k=5
            )
            
            return knowledge
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve IAQ knowledge: {e}")
            return []
    
    async def _generate_enhanced_insights(self, analysis_results: Dict[str, Any], knowledge: List[Dict[str, Any]]) -> List[InsightResult]:
        """生成增强的洞察（结合IAQ知识）"""
        # 首先生成基础洞察
        basic_insights = await self._generate_insights(analysis_results)
        
        # 然后基于知识增强洞察
        enhanced_insights = []
        
        for insight in basic_insights:
            # 查找相关知识
            relevant_knowledge = self._find_relevant_knowledge(insight, knowledge)
            
            if relevant_knowledge:
                # 增强洞察内容
                enhanced_insight = InsightResult(
                    type=insight.type,
                    title=insight.title,
                    insight=f"{insight.insight} {self._format_knowledge_enhancement(relevant_knowledge)}",
                    confidence=min(insight.confidence * 1.2, 0.95),  # 知识支持提高置信度
                    recommendations=insight.recommendations + self._extract_knowledge_recommendations(relevant_knowledge),
                    supporting_data={
                        **insight.supporting_data,
                        "knowledge_references": [k.get("metadata", {}).get("source", "Unknown") for k in relevant_knowledge]
                    }
                )
                enhanced_insights.append(enhanced_insight)
            else:
                enhanced_insights.append(insight)
        
        # 添加基于知识的额外洞察
        knowledge_insights = await self._generate_knowledge_based_insights(analysis_results, knowledge)
        enhanced_insights.extend(knowledge_insights)
        
        return enhanced_insights
    
    async def _check_iaq_compliance(self, analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """检查IAQ合规性"""
        compliance_results = {
            "overall_compliance": True,
            "violations": [],
            "warnings": [],
            "recommendations": []
        }
        
        statistics = analysis_results.get("statistics", {})
        
        # 检查各项IAQ指标
        for metric, stats in statistics.items():
            if metric in self.domain_knowledge["iaq_metrics"]:
                metric_info = self.domain_knowledge["iaq_metrics"][metric]
                ideal_range = metric_info.get("ideal_range", [])
                
                if len(ideal_range) == 2 and "mean" in stats:
                    mean_val = stats["mean"]
                    
                    if mean_val < ideal_range[0]:
                        compliance_results["violations"].append({
                            "metric": metric,
                            "value": mean_val,
                            "standard": f"Below minimum {ideal_range[0]} {metric_info['unit']}",
                            "severity": "high" if metric in ["co2", "temperature"] else "medium"
                        })
                        compliance_results["overall_compliance"] = False
                    elif mean_val > ideal_range[1]:
                        compliance_results["violations"].append({
                            "metric": metric,
                            "value": mean_val,
                            "standard": f"Above maximum {ideal_range[1]} {metric_info['unit']}",
                            "severity": "high" if metric in ["co2", "pm25"] else "medium"
                        })
                        compliance_results["overall_compliance"] = False
                    elif abs(mean_val - ideal_range[0]) < 2 or abs(mean_val - ideal_range[1]) < 2:
                        compliance_results["warnings"].append({
                            "metric": metric,
                            "value": mean_val,
                            "message": f"Near boundary of acceptable range"
                        })
        
        # 生成合规性建议
        if compliance_results["violations"]:
            compliance_results["recommendations"] = self._generate_compliance_recommendations(compliance_results["violations"])
        
        return compliance_results
    
    def _has_anomaly(self, analysis_results: Dict[str, Any]) -> bool:
        """增强的IAQ异常检测"""
        statistics = analysis_results.get("statistics", {})
        anomalies = []
        
        for metric, stats in statistics.items():
            if metric in self.domain_knowledge["iaq_metrics"]:
                metric_info = self.domain_knowledge["iaq_metrics"][metric]
                ideal_range = metric_info.get("ideal_range", [])
                
                if "mean" in stats and len(ideal_range) == 2:
                    mean_val = stats["mean"]
                    std_val = stats.get("std", 0)
                    
                    # 检查均值是否超出理想范围
                    if mean_val < ideal_range[0] or mean_val > ideal_range[1]:
                        anomalies.append({"type": "out_of_range", "metric": metric})
                    
                    # 检查变异性（高标准差）
                    if std_val > mean_val * 0.3:  # 变异系数>30%
                        anomalies.append({"type": "high_variability", "metric": metric})
                    
                    # 检查极值
                    if "min" in stats and "max" in stats:
                        # 检查是否有极端值
                        if stats["min"] < ideal_range[0] * 0.5 or stats["max"] > ideal_range[1] * 1.5:
                            anomalies.append({"type": "extreme_values", "metric": metric})
        
        # 存储异常信息供后续使用
        self._detected_anomalies = anomalies
        return len(anomalies) > 0
    
    async def _detect_iaq_patterns(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """检测IAQ数据中的模式"""
        patterns = {
            "temporal_patterns": [],
            "correlation_patterns": [],
            "anomaly_patterns": []
        }
        
        # 时间模式检测
        if "timestamp" in data and isinstance(data["timestamp"], list):
            # 检查是否有明显的时间趋势
            for metric in ["temperature", "co2", "humidity"]:
                if metric in data:
                    values = data[metric]
                    if self._detect_trend(values):
                        patterns["temporal_patterns"].append({
                            "metric": metric,
                            "pattern": "trending",
                            "direction": "increasing" if values[-1] > values[0] else "decreasing"
                        })
        
        # 相关性模式检测
        correlation_pairs = [
            ("temperature", "humidity"),
            ("co2", "occupancy"),
            ("pm25", "voc")
        ]
        
        for metric1, metric2 in correlation_pairs:
            if metric1 in data and metric2 in data:
                corr = self._calculate_correlation(data[metric1], data[metric2])
                if abs(corr) > 0.7:
                    patterns["correlation_patterns"].append({
                        "metrics": f"{metric1}-{metric2}",
                        "correlation": corr,
                        "strength": "strong"
                    })
        
        # 异常模式检测
        if hasattr(self, "_detected_anomalies"):
            patterns["anomaly_patterns"] = self._detected_anomalies
        
        return patterns
    
    def _detect_trend(self, values: List[float]) -> bool:
        """检测时间序列趋势"""
        if len(values) < 3:
            return False
        
        # 简单的趋势检测：检查是否持续上升或下降
        differences = [values[i+1] - values[i] for i in range(len(values)-1)]
        positive_count = sum(1 for d in differences if d > 0)
        
        # 如果70%以上的差值同向，认为有趋势
        return positive_count > len(differences) * 0.7 or positive_count < len(differences) * 0.3
    
    def _calculate_correlation(self, x: List[float], y: List[float]) -> float:
        """计算两个序列的相关系数"""
        if len(x) != len(y) or len(x) < 2:
            return 0.0
        
        try:
            # 计算皮尔逊相关系数
            x_mean = np.mean(x)
            y_mean = np.mean(y)
            
            numerator = sum((xi - x_mean) * (yi - y_mean) for xi, yi in zip(x, y))
            denominator = np.sqrt(sum((xi - x_mean)**2 for xi in x) * sum((yi - y_mean)**2 for yi in y))
            
            if denominator == 0:
                return 0.0
                
            return numerator / denominator
            
        except Exception:
            return 0.0
    
    def _find_relevant_knowledge(self, insight: InsightResult, knowledge: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """查找与洞察相关的知识"""
        relevant = []
        insight_keywords = insight.type.lower().split("_") + insight.title.lower().split()
        
        for k in knowledge:
            content = k.get("content", "").lower()
            if any(keyword in content for keyword in insight_keywords):
                relevant.append(k)
        
        return relevant[:2]  # 最多返回2个相关知识
    
    def _format_knowledge_enhancement(self, knowledge: List[Dict[str, Any]]) -> str:
        """格式化知识增强内容"""
        if not knowledge:
            return ""
        
        enhancements = []
        for k in knowledge:
            content = k.get("content", "")
            # 提取关键信息
            if "standard" in content.lower():
                enhancements.append(f"According to industry standards, {content[:100]}...")
            elif "case" in content.lower():
                enhancements.append(f"Similar cases show that {content[:100]}...")
        
        return " ".join(enhancements)
    
    def _extract_knowledge_recommendations(self, knowledge: List[Dict[str, Any]]) -> List[str]:
        """从知识中提取建议"""
        recommendations = []
        for k in knowledge:
            metadata = k.get("metadata", {})
            if metadata.get("content_type") == "case_study":
                recommendations.append("Review similar case study for best practices")
            elif metadata.get("content_type") == "regulatory":
                recommendations.append("Ensure compliance with relevant standards")
        
        return recommendations
    
    async def _generate_knowledge_based_insights(self, analysis_results: Dict[str, Any], knowledge: List[Dict[str, Any]]) -> List[InsightResult]:
        """基于知识生成额外的洞察"""
        knowledge_insights = []
        
        # 检查是否有惊喜模式
        surprise_patterns = [k for k in knowledge if k.get("metadata", {}).get("content_type") == "insight_pattern"]
        
        for pattern in surprise_patterns:
            insight = InsightResult(
                type="knowledge_insight",
                title="Industry Pattern Detected",
                insight=f"Your data shows patterns similar to: {pattern.get('content', '')[:200]}...",
                confidence=0.75,
                recommendations=["Investigate this pattern further", "Compare with industry benchmarks"],
                supporting_data={"source": pattern.get("metadata", {}).get("source", "Knowledge Base")}
            )
            knowledge_insights.append(insight)
        
        return knowledge_insights
    
    def _generate_compliance_recommendations(self, violations: List[Dict[str, Any]]) -> List[str]:
        """生成合规性建议"""
        recommendations = []
        
        for violation in violations:
            metric = violation["metric"]
            severity = violation["severity"]
            
            if metric == "co2" and severity == "high":
                recommendations.append("Urgent: Increase ventilation rate to reduce CO2 levels")
            elif metric == "temperature":
                if "Below" in violation["standard"]:
                    recommendations.append("Increase heating setpoint or check HVAC performance")
                else:
                    recommendations.append("Decrease cooling setpoint or improve air circulation")
            elif metric == "humidity":
                if "Below" in violation["standard"]:
                    recommendations.append("Consider humidification to improve comfort")
                else:
                    recommendations.append("Increase dehumidification or ventilation")
            elif metric == "pm25":
                recommendations.append("Check air filtration system and consider upgrading filters")
        
        return recommendations
    
    async def _generate_pattern_insights(self, patterns: Dict[str, Any]) -> List[InsightResult]:
        """生成模式洞察"""
        insights = []
        
        # 时间模式洞察
        if patterns.get("temporal_patterns"):
            for pattern in patterns["temporal_patterns"]:
                insight = InsightResult(
                    type="temporal_pattern",
                    title=f"{pattern['metric'].title()} Trend Detected",
                    insight=f"{pattern['metric'].title()} shows a {pattern['direction']} trend over time. This may indicate changing environmental conditions or system performance.",
                    confidence=0.8,
                    recommendations=[
                        f"Monitor {pattern['metric']} trends closely",
                        "Investigate root cause of the trend",
                        "Consider preventive actions if trend continues"
                    ],
                    supporting_data=pattern
                )
                insights.append(insight)
        
        # 相关性模式洞察
        if patterns.get("correlation_patterns"):
            for pattern in patterns["correlation_patterns"]:
                insight = InsightResult(
                    type="correlation_pattern",
                    title=f"Strong Correlation: {pattern['metrics']}",
                    insight=f"Found {pattern['strength']} correlation ({pattern['correlation']:.2f}) between {pattern['metrics']}. This suggests these metrics are interdependent.",
                    confidence=0.85,
                    recommendations=[
                        "Consider these metrics together when making adjustments",
                        "Use this relationship for predictive control"
                    ],
                    supporting_data=pattern
                )
                insights.append(insight)
        
        return insights
    
    async def _generate_anomaly_insight(self, anomaly_patterns: List[Dict[str, Any]], anomaly_score: float) -> Optional[InsightResult]:
        """生成异常洞察"""
        if not anomaly_patterns:
            return None
        
        # 按异常类型分组
        anomaly_types = {}
        for anomaly in anomaly_patterns:
            anomaly_type = anomaly["type"]
            if anomaly_type not in anomaly_types:
                anomaly_types[anomaly_type] = []
            anomaly_types[anomaly_type].append(anomaly["metric"])
        
        # 构建详细的异常描述
        descriptions = []
        severity = "low"
        
        if "out_of_range" in anomaly_types:
            descriptions.append(f"Metrics out of acceptable range: {', '.join(anomaly_types['out_of_range'])}")
            severity = "high"
        
        if "high_variability" in anomaly_types:
            descriptions.append(f"High variability detected in: {', '.join(anomaly_types['high_variability'])}")
            if severity == "low":
                severity = "medium"
        
        if "extreme_values" in anomaly_types:
            descriptions.append(f"Extreme values found in: {', '.join(anomaly_types['extreme_values'])}")
            severity = "high"
        
        return InsightResult(
            type="anomaly_detection",
            title="IAQ Anomalies Detected",
            insight=f"Multiple anomalies detected (score: {anomaly_score:.2%}). " + " ".join(descriptions),
            confidence=0.9,
            recommendations=[
                "Immediate investigation recommended",
                "Check sensor calibration",
                "Review HVAC system operation",
                "Consider occupant complaints or feedback"
            ],
            supporting_data={
                "anomaly_score": anomaly_score,
                "anomaly_types": anomaly_types,
                "severity": severity
            }
        )