"""
Visualization Agent - 可视化智能体
负责根据数据类型选择图表、生成可视化代码并返回图片文件
"""

import os
import uuid
import json
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import io
import base64

from .base_agent import BaseAgent, AgentRequest, AgentResponse
from app.services.model_manager import ModelManager


@dataclass
class ChartConfig:
    """图表配置数据结构"""
    chart_type: str  # 图表类型
    title: str  # 图表标题
    x_axis: str  # X轴标签
    y_axis: str  # Y轴标签
    color_scheme: str  # 颜色方案
    size: Tuple[int, int]  # 图表大小 (width, height)
    style: str  # 图表样式


@dataclass
class VisualizationResult:
    """可视化结果数据结构"""
    chart_path: str  # 图片文件路径
    chart_type: str  # 图表类型
    title: str  # 图表标题
    description: str  # 图表描述
    code: str  # 生成的代码
    metadata: Dict[str, Any]  # 元数据


class VisualizationAgent(BaseAgent):
    """
    可视化智能体
    
    核心职责：
    1. 根据数据类型选择合适的图表
    2. 生成可视化代码
    3. 创建图表并保存为图片文件
    4. 提供图表的描述和元数据
    """
    
    def __init__(self, model_manager: ModelManager, charts_path: str = "storage/charts"):
        super().__init__("Visualizer", model_manager)
        self.charts_path = Path(charts_path)
        self.supported_chart_types = []
        self.chart_templates = {}
        
    async def _initialize_agent(self):
        """初始化可视化智能体"""
        # 确保图表存储目录存在
        self.charts_path.mkdir(parents=True, exist_ok=True)
        
        # 设置matplotlib后端和样式
        plt.style.use('seaborn-v0_8')
        sns.set_palette("husl")
        
        # 定义支持的图表类型
        self.supported_chart_types = [
            "line_chart",      # 线性图
            "bar_chart",       # 柱状图
            "scatter_plot",    # 散点图
            "histogram",       # 直方图
            "box_plot",        # 箱线图
            "correlation_matrix",  # 相关性热力图
            "time_series",     # 时间序列图
            "distribution",    # 分布图
            "heatmap"         # 热力图
        ]
        
        # 加载图表模板
        await self._load_chart_templates()
        
        # 设置能力列表
        self.capabilities = [
            "chart_type_selection",
            "data_visualization",
            "code_generation", 
            "file_export",
            "interactive_charts"
        ]
        
        self.logger.info(f"Visualization Agent initialized with {len(self.supported_chart_types)} chart types")
    
    async def process_request(self, request: AgentRequest) -> AgentResponse:
        """处理可视化请求"""
        try:
            if request.request_type == "create_visualization":
                result, exec_time = await self._measure_execution_time(
                    self._create_visualization, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "suggest_chart_types":
                result, exec_time = await self._measure_execution_time(
                    self._suggest_chart_types, request.data
                )
                return self._create_success_response(result, exec_time)
                
            elif request.request_type == "generate_chart_code":
                result, exec_time = await self._measure_execution_time(
                    self._generate_chart_code, request.data
                )
                return self._create_success_response(result, exec_time)
                
            else:
                return self._create_error_response(f"Unsupported request type: {request.request_type}")
                
        except Exception as e:
            self.logger.error(f"Error processing visualization request: {e}")
            return self._create_error_response(str(e))
    
    def get_capabilities(self) -> List[str]:
        """返回可视化智能体能力列表"""
        return self.capabilities
    
    async def _create_visualization(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """创建完整的可视化"""
        # 1. 分析数据特征
        data_analysis = await self._analyze_data_characteristics(data)
        
        # 2. 选择图表类型
        chart_suggestions = await self._suggest_chart_types(data_analysis)
        selected_chart = chart_suggestions[0] if chart_suggestions else "line_chart"
        
        # 3. 生成图表配置
        chart_config = await self._generate_chart_config(selected_chart, data_analysis)
        
        # 4. 创建可视化
        visualization_result = await self._create_chart(data, chart_config)
        
        return {
            "data_analysis": data_analysis,
            "chart_suggestions": chart_suggestions,
            "selected_chart": selected_chart,
            "chart_config": chart_config.__dict__,
            "visualization": visualization_result.__dict__
        }
    
    async def _analyze_data_characteristics(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """分析数据特征"""
        analysis = {
            "variables": [],
            "data_types": {},
            "temporal": False,
            "numeric_count": 0,
            "categorical_count": 0,
            "correlation_potential": False
        }
        
        data_content = data.get("data_content", {})
        
        for key, values in data_content.items():
            analysis["variables"].append(key)
            
            if isinstance(values, list):
                # 检查数据类型
                if all(isinstance(v, (int, float)) for v in values):
                    analysis["data_types"][key] = "numeric"
                    analysis["numeric_count"] += 1
                elif any("time" in key.lower() or "date" in key.lower() for k in [key]):
                    analysis["data_types"][key] = "temporal"
                    analysis["temporal"] = True
                else:
                    analysis["data_types"][key] = "categorical"
                    analysis["categorical_count"] += 1
        
        # 判断是否适合相关性分析
        analysis["correlation_potential"] = analysis["numeric_count"] >= 2
        
        return analysis
    
    async def _suggest_chart_types(self, data_analysis: Dict[str, Any]) -> List[str]:
        """根据数据特征建议图表类型"""
        suggestions = []
        
        numeric_count = data_analysis.get("numeric_count", 0)
        temporal = data_analysis.get("temporal", False)
        correlation_potential = data_analysis.get("correlation_potential", False)
        
        if temporal:
            suggestions.extend(["time_series", "line_chart"])
        
        if correlation_potential:
            suggestions.extend(["correlation_matrix", "scatter_plot"])
        
        if numeric_count >= 1:
            suggestions.extend(["histogram", "box_plot", "bar_chart"])
        
        if numeric_count >= 3:
            suggestions.append("heatmap")
        
        # 默认建议
        if not suggestions:
            suggestions = ["bar_chart", "line_chart"]
        
        return list(dict.fromkeys(suggestions))  # 去重并保持顺序
    
    async def _generate_chart_config(self, chart_type: str, data_analysis: Dict[str, Any]) -> ChartConfig:
        """生成图表配置"""
        variables = data_analysis.get("variables", [])
        
        # 基本配置
        config = ChartConfig(
            chart_type=chart_type,
            title=f"{chart_type.replace('_', ' ').title()} Analysis",
            x_axis=variables[0] if variables else "X",
            y_axis=variables[1] if len(variables) > 1 else "Y",
            color_scheme="husl",
            size=(10, 6),
            style="seaborn"
        )
        
        # 根据图表类型调整配置
        if chart_type == "correlation_matrix":
            config.title = "Correlation Matrix"
            config.size = (8, 8)
        elif chart_type == "time_series":
            config.title = "Time Series Analysis"
            config.x_axis = "Time"
        elif chart_type == "histogram":
            config.title = "Distribution Analysis"
            config.x_axis = "Value"
            config.y_axis = "Frequency"
        
        return config
    
    async def _create_chart(self, data: Dict[str, Any], config: ChartConfig) -> VisualizationResult:
        """创建图表"""
        # 生成唯一的文件名
        chart_id = str(uuid.uuid4())[:8]
        filename = f"{config.chart_type}_{chart_id}.png"
        chart_path = self.charts_path / filename
        
        # 准备数据
        data_content = data.get("data_content", {})
        
        try:
            # 创建图表
            plt.figure(figsize=config.size)
            
            if config.chart_type == "line_chart":
                code = await self._create_line_chart(data_content, config)
            elif config.chart_type == "scatter_plot":
                code = await self._create_scatter_plot(data_content, config)
            elif config.chart_type == "correlation_matrix":
                code = await self._create_correlation_matrix(data_content, config)
            elif config.chart_type == "histogram":
                code = await self._create_histogram(data_content, config)
            elif config.chart_type == "time_series":
                code = await self._create_time_series(data_content, config)
            else:
                code = await self._create_default_chart(data_content, config)
            
            # 设置标题和标签
            plt.title(config.title, fontsize=14, fontweight='bold')
            plt.xlabel(config.x_axis)
            plt.ylabel(config.y_axis)
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # 保存图表
            plt.savefig(chart_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            # 生成描述
            description = await self._generate_chart_description(config.chart_type, data_content)
            
            return VisualizationResult(
                chart_path=str(chart_path),
                chart_type=config.chart_type,
                title=config.title,
                description=description,
                code=code,
                metadata={
                    "chart_id": chart_id,
                    "created_at": datetime.now().isoformat(),
                    "data_variables": list(data_content.keys()),
                    "file_size": chart_path.stat().st_size if chart_path.exists() else 0
                }
            )
            
        except Exception as e:
            self.logger.error(f"Chart creation failed: {e}")
            raise
    
    async def _create_line_chart(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建线性图"""
        code_lines = []
        
        for i, (key, values) in enumerate(data.items()):
            if isinstance(values, list) and all(isinstance(v, (int, float)) for v in values):
                x = list(range(len(values)))
                plt.plot(x, values, marker='o', label=key, linewidth=2)
                code_lines.append(f"plt.plot({x}, {values}, marker='o', label='{key}', linewidth=2)")
        
        plt.legend()
        code_lines.append("plt.legend()")
        
        return "\n".join(code_lines)
    
    async def _create_scatter_plot(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建散点图"""
        variables = list(data.keys())
        if len(variables) >= 2:
            x_data = data[variables[0]]
            y_data = data[variables[1]]
            
            if (isinstance(x_data, list) and isinstance(y_data, list) and 
                len(x_data) == len(y_data) and
                all(isinstance(v, (int, float)) for v in x_data + y_data)):
                
                plt.scatter(x_data, y_data, alpha=0.7, s=50)
                return f"plt.scatter({x_data}, {y_data}, alpha=0.7, s=50)"
        
        return "# Unable to create scatter plot - insufficient numeric data"
    
    async def _create_correlation_matrix(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建相关性热力图"""
        # 过滤数值数据
        numeric_data = {}
        for key, values in data.items():
            if isinstance(values, list) and all(isinstance(v, (int, float)) for v in values):
                numeric_data[key] = values
        
        if len(numeric_data) >= 2:
            # 创建DataFrame
            df = pd.DataFrame(numeric_data)
            correlation_matrix = df.corr()
            
            # 创建热力图
            sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0,
                       square=True, linewidths=0.5)
            
            return f"# Correlation matrix for: {list(numeric_data.keys())}\nsns.heatmap(correlation_matrix, annot=True, cmap='coolwarm')"
        
        return "# Unable to create correlation matrix - insufficient numeric variables"
    
    async def _create_histogram(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建直方图"""
        for key, values in data.items():
            if isinstance(values, list) and all(isinstance(v, (int, float)) for v in values):
                plt.hist(values, bins=20, alpha=0.7, label=key, edgecolor='black')
                plt.legend()
                return f"plt.hist({values}, bins=20, alpha=0.7, label='{key}', edgecolor='black')"
        
        return "# No numeric data found for histogram"
    
    async def _create_time_series(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建时间序列图"""
        # 简化版时间序列，使用索引作为时间轴
        return await self._create_line_chart(data, config)
    
    async def _create_default_chart(self, data: Dict[str, Any], config: ChartConfig) -> str:
        """创建默认图表"""
        return await self._create_line_chart(data, config)
    
    async def _generate_chart_description(self, chart_type: str, data: Dict[str, Any]) -> str:
        """生成图表描述"""
        variable_count = len(data)
        data_points = max(len(v) for v in data.values() if isinstance(v, list))
        
        descriptions = {
            "line_chart": f"Line chart showing trends across {variable_count} variables with {data_points} data points.",
            "scatter_plot": f"Scatter plot visualizing the relationship between two variables with {data_points} observations.",
            "correlation_matrix": f"Correlation heatmap showing relationships between {variable_count} numeric variables.",
            "histogram": f"Histogram displaying the distribution of values with {data_points} observations.",
            "time_series": f"Time series plot tracking changes over {data_points} time periods."
        }
        
        return descriptions.get(chart_type, f"Chart visualizing {variable_count} variables.")
    
    async def _generate_chart_code(self, data: Dict[str, Any]) -> Dict[str, str]:
        """生成可视化代码"""
        chart_type = data.get("chart_type", "line_chart")
        config = ChartConfig(
            chart_type=chart_type,
            title="Generated Chart",
            x_axis="X",
            y_axis="Y",
            color_scheme="default",
            size=(10, 6),
            style="default"
        )
        
        data_content = data.get("data_content", {})
        
        if chart_type == "line_chart":
            code = await self._create_line_chart(data_content, config)
        elif chart_type == "scatter_plot":
            code = await self._create_scatter_plot(data_content, config)
        elif chart_type == "correlation_matrix":
            code = await self._create_correlation_matrix(data_content, config)
        else:
            code = await self._create_default_chart(data_content, config)
        
        full_code = f"""
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

# Chart creation code
{code}

# Styling
plt.title('{config.title}')
plt.xlabel('{config.x_axis}')
plt.ylabel('{config.y_axis}')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
"""
        
        return {
            "chart_type": chart_type,
            "code": full_code.strip(),
            "description": await self._generate_chart_description(chart_type, data_content)
        }
    
    async def _load_chart_templates(self):
        """加载图表模板"""
        # 这里可以从文件加载预定义的图表模板
        self.chart_templates = {
            "environmental_dashboard": {
                "charts": ["time_series", "correlation_matrix", "box_plot"],
                "layout": "2x2",
                "color_scheme": "viridis"
            },
            "comparative_analysis": {
                "charts": ["bar_chart", "scatter_plot"],
                "layout": "1x2", 
                "color_scheme": "Set1"
            }
        }
    
    async def get_chart_file(self, chart_path: str) -> Optional[bytes]:
        """获取图表文件内容"""
        try:
            chart_file = Path(chart_path)
            if chart_file.exists():
                return chart_file.read_bytes()
            return None
        except Exception as e:
            self.logger.error(f"Failed to read chart file: {e}")
            return None
    
    async def list_generated_charts(self) -> List[Dict[str, Any]]:
        """列出已生成的图表"""
        charts = []
        try:
            for chart_file in self.charts_path.glob("*.png"):
                charts.append({
                    "filename": chart_file.name,
                    "path": str(chart_file),
                    "size": chart_file.stat().st_size,
                    "created": datetime.fromtimestamp(chart_file.stat().st_ctime).isoformat()
                })
        except Exception as e:
            self.logger.error(f"Failed to list charts: {e}")
        
        return sorted(charts, key=lambda x: x["created"], reverse=True)