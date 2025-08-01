"""
简化版洞察引擎 - 基础功能实现
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class InsightResult:
    """洞察结果数据结构"""
    type: str
    title: str
    insight: str
    confidence_score: float
    recommendations: List[str]


class InsightEngine:
    """简化版洞察引擎"""
    
    def __init__(self):
        pass
    
    async def generate_deep_insights(
        self, 
        data: Dict, 
        historical_data: Optional[List[Dict]] = None,
        prediction_data: Optional[List[Dict]] = None,
        context: Optional[Dict] = None
    ) -> List[InsightResult]:
        """生成基础洞察分析"""
        
        insights = []
        
        try:
            # 简单的模拟洞察
            if "temperature" in data:
                temp_insight = self._analyze_temperature(data)
                if temp_insight:
                    insights.append(temp_insight)
            
            if "co2" in data:
                co2_insight = self._analyze_co2(data)
                if co2_insight:
                    insights.append(co2_insight)
            
            if "humidity" in data:
                humidity_insight = self._analyze_humidity(data)
                if humidity_insight:
                    insights.append(humidity_insight)
            
            if "occupancy" in data:
                occupancy_insight = self._analyze_occupancy(data)
                if occupancy_insight:
                    insights.append(occupancy_insight)
            
            # 组合分析
            combo_insight = self._analyze_combinations(data)
            if combo_insight:
                insights.append(combo_insight)
            
            return insights[:10]  # 返回前10个
            
        except Exception as e:
            return [InsightResult(
                type="error",
                title="Analysis Error",
                insight=f"Failed to generate insights: {str(e)}",
                confidence_score=0.0,
                recommendations=["Check data format and try again"]
            )]
    
    def _analyze_temperature(self, data: Dict) -> Optional[InsightResult]:
        """分析温度数据"""
        try:
            temp_values = data.get("temperature", [])
            if not temp_values or not isinstance(temp_values, list):
                return None
            
            avg_temp = sum(temp_values) / len(temp_values)
            
            if avg_temp > 26:
                return InsightResult(
                    type="temperature_analysis",
                    title="High Temperature Alert",
                    insight=f"Average temperature of {avg_temp:.1f}°C exceeds optimal comfort range. This could impact occupant comfort and increase cooling costs.",
                    confidence_score=0.8,
                    recommendations=[
                        "Consider adjusting HVAC setpoints",
                        "Check for heat sources or solar gain",
                        "Monitor energy consumption patterns"
                    ]
                )
            elif avg_temp < 20:
                return InsightResult(
                    type="temperature_analysis", 
                    title="Low Temperature Alert",
                    insight=f"Average temperature of {avg_temp:.1f}°C is below optimal comfort range. This may cause discomfort and increase heating costs.",
                    confidence_score=0.8,
                    recommendations=[
                        "Increase heating setpoints gradually",
                        "Check for air leaks or insulation issues",
                        "Consider zone-based temperature control"
                    ]
                )
            else:
                return InsightResult(
                    type="temperature_analysis",
                    title="Temperature Within Range",
                    insight=f"Average temperature of {avg_temp:.1f}°C is within acceptable comfort range.",
                    confidence_score=0.9,
                    recommendations=["Continue monitoring for optimal performance"]
                )
                
        except Exception:
            return None
    
    def _analyze_humidity(self, data: Dict) -> Optional[InsightResult]:
        """分析湿度"""
        humidity_vals = data.get("humidity", [])
        if not humidity_vals: return None
        avg = sum(humidity_vals) / len(humidity_vals)
        if avg > 70:
            return InsightResult("humidity", "High Humidity", f"Humidity {avg:.1f}% too high", 0.8, ["Dehumidify"])
        elif avg < 30:
            return InsightResult("humidity", "Low Humidity", f"Humidity {avg:.1f}% too low", 0.8, ["Humidify"])
        return InsightResult("humidity", "OK Humidity", f"Humidity {avg:.1f}% OK", 0.7, ["Monitor"])
    
    def _analyze_occupancy(self, data: Dict) -> Optional[InsightResult]:
        """分析人数"""
        occ_vals = data.get("occupancy", [])
        if not occ_vals: return None
        avg = sum(occ_vals) / len(occ_vals)
        if avg > 50:
            return InsightResult("occupancy", "High Density", f"{avg:.0f} people - high density", 0.9, ["Increase ventilation"])
        elif avg < 5:
            return InsightResult("occupancy", "Low Usage", f"{avg:.1f} people - underused space", 0.8, ["Reduce HVAC"])
        return InsightResult("occupancy", "Normal Usage", f"{avg:.1f} people - normal", 0.7, ["Continue monitoring"])
    
    def _analyze_combinations(self, data: Dict) -> Optional[InsightResult]:
        """组合分析"""
        if len(data) < 2: return None
        return InsightResult("combo", "Multi-Parameter", "Multiple factors analyzed together", 0.6, ["Holistic optimization"])
    
    def _analyze_co2(self, data: Dict) -> Optional[InsightResult]:
        """分析CO2数据"""
        try:
            co2_values = data.get("co2", [])
            if not co2_values or not isinstance(co2_values, list):
                return None
            
            avg_co2 = sum(co2_values) / len(co2_values)
            
            if avg_co2 > 1000:
                return InsightResult(
                    type="air_quality_analysis",
                    title="Poor Air Quality Detected",
                    insight=f"Average CO2 level of {avg_co2:.0f} ppm indicates poor ventilation. This can impact cognitive performance and comfort.",
                    confidence_score=0.9,
                    recommendations=[
                        "Increase fresh air ventilation",
                        "Check HVAC system operation",
                        "Consider demand-controlled ventilation"
                    ]
                )
            elif avg_co2 < 600:
                return InsightResult(
                    type="air_quality_analysis",
                    title="Excellent Air Quality",
                    insight=f"Average CO2 level of {avg_co2:.0f} ppm indicates excellent air quality and ventilation.",
                    confidence_score=0.9,
                    recommendations=["Maintain current ventilation settings"]
                )
            else:
                return InsightResult(
                    type="air_quality_analysis",
                    title="Good Air Quality",
                    insight=f"Average CO2 level of {avg_co2:.0f} ppm is within acceptable range.",
                    confidence_score=0.8,
                    recommendations=["Continue monitoring air quality trends"]
                )
                
        except Exception:
            return None
    
    def _analyze_humidity(self, data: Dict) -> Optional[InsightResult]:
        """分析湿度"""
        humidity_vals = data.get("humidity", [])
        if not humidity_vals: return None
        avg = sum(humidity_vals) / len(humidity_vals)
        if avg > 70:
            return InsightResult("humidity", "High Humidity", f"Humidity {avg:.1f}% too high", 0.8, ["Dehumidify"])
        elif avg < 30:
            return InsightResult("humidity", "Low Humidity", f"Humidity {avg:.1f}% too low", 0.8, ["Humidify"])
        return InsightResult("humidity", "OK Humidity", f"Humidity {avg:.1f}% OK", 0.7, ["Monitor"])
    
    def _analyze_occupancy(self, data: Dict) -> Optional[InsightResult]:
        """分析人数"""
        occ_vals = data.get("occupancy", [])
        if not occ_vals: return None
        avg = sum(occ_vals) / len(occ_vals)
        if avg > 50:
            return InsightResult("occupancy", "High Density", f"{avg:.0f} people - high density", 0.9, ["Increase ventilation"])
        elif avg < 5:
            return InsightResult("occupancy", "Low Usage", f"{avg:.1f} people - underused space", 0.8, ["Reduce HVAC"])
        return InsightResult("occupancy", "Normal Usage", f"{avg:.1f} people - normal", 0.7, ["Continue monitoring"])
    
    def _analyze_combinations(self, data: Dict) -> Optional[InsightResult]:
        """组合分析"""
        if len(data) < 2: return None
        return InsightResult("combo", "Multi-Parameter", "Multiple factors analyzed together", 0.6, ["Holistic optimization"])