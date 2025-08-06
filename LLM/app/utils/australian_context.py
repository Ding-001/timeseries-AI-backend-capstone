"""
Australian Building Context - 澳大利亚建筑环境上下文
提供澳大利亚建筑标准和环境数据的上下文信息
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import math


class AustralianBuildingContext:
    """
    澳大利亚建筑环境上下文类
    提供本地化的建筑标准、气候数据和法规要求
    """
    
    def __init__(self):
        # 澳大利亚建筑标准
        self.building_standards = {
            "temperature": {
                "optimal_range": {"min": 20, "max": 26},  # °C
                "acceptable_range": {"min": 18, "max": 28},
                "energy_efficient_range": {"min": 21, "max": 25}
            },
            "humidity": {
                "optimal_range": {"min": 40, "max": 60},  # %RH
                "acceptable_range": {"min": 30, "max": 70},
                "mold_prevention": {"max": 65}
            },
            "co2": {
                "excellent": {"max": 600},  # ppm
                "good": {"max": 800},
                "acceptable": {"max": 1000},
                "poor": {"min": 1000}
            },
            "ventilation": {
                "minimum_fresh_air": 10,  # L/s/person (AS 1668.2)
                "recommended_fresh_air": 15,
                "high_performance": 25
            }
        }
        
        # 澳大利亚气候区域
        self.climate_zones = {
            "sydney": {
                "zone": "5 - Temperate",
                "heating_degree_days": 1100,
                "cooling_degree_days": 300,
                "humidity_category": "moderate",
                "typical_temp_range": {"winter": {"min": 8, "max": 18}, "summer": {"min": 19, "max": 26}}
            },
            "melbourne": {
                "zone": "6 - Mild temperate", 
                "heating_degree_days": 1400,
                "cooling_degree_days": 200,
                "humidity_category": "moderate",
                "typical_temp_range": {"winter": {"min": 6, "max": 14}, "summer": {"min": 14, "max": 25}}
            },
            "brisbane": {
                "zone": "2 - Hot humid summer, warm winter",
                "heating_degree_days": 300,
                "cooling_degree_days": 1200,
                "humidity_category": "high",
                "typical_temp_range": {"winter": {"min": 10, "max": 21}, "summer": {"min": 21, "max": 29}}
            },
            "perth": {
                "zone": "5 - Temperate",
                "heating_degree_days": 1000,
                "cooling_degree_days": 400,
                "humidity_category": "moderate",
                "typical_temp_range": {"winter": {"min": 8, "max": 18}, "summer": {"min": 17, "max": 30}}
            }
        }
        
        # 能效评级标准
        self.energy_ratings = {
            "nabers": {
                "excellent": {"min": 5.5, "max": 6.0},
                "very_good": {"min": 4.5, "max": 5.4},
                "good": {"min": 3.5, "max": 4.4},
                "average": {"min": 2.5, "max": 3.4},
                "poor": {"min": 0, "max": 2.4}
            },
            "green_star": {
                "world_leader": {"min": 75},
                "excellent": {"min": 60, "max": 74},
                "good": {"min": 45, "max": 59},
                "satisfactory": {"min": 30, "max": 44}
            }
        }
        
        # 工作时间和人员密度标准
        self.occupancy_standards = {
            "office": {
                "typical_density": 10,  # m²/person
                "peak_hours": {"start": 9, "end": 17},
                "lunch_break": {"start": 12, "end": 13},
                "meeting_rooms": 6  # m²/person when in use
            },
            "retail": {
                "typical_density": 5,
                "peak_hours": {"start": 10, "end": 18},
                "weekend_factor": 1.5
            },
            "education": {
                "classroom_density": 2.5,
                "peak_hours": {"start": 9, "end": 15},
                "holiday_factor": 0.1
            }
        }
    
    def evaluate_comfort_compliance(self, measurements: Dict[str, float], 
                                  building_type: str = "office") -> Dict[str, Any]:
        """评估舒适度合规性"""
        results = {
            "overall_compliance": True,
            "compliance_score": 0.0,
            "violations": [],
            "recommendations": []
        }
        
        try:
            # 温度评估
            if "temperature" in measurements:
                temp = measurements["temperature"]
                temp_result = self._evaluate_temperature(temp)
                results["temperature"] = temp_result
                
                if not temp_result["compliant"]:
                    results["overall_compliance"] = False
                    results["violations"].append(temp_result["violation"])
                    results["recommendations"].extend(temp_result["recommendations"])
            
            # 湿度评估
            if "humidity" in measurements:
                humidity = measurements["humidity"]
                humidity_result = self._evaluate_humidity(humidity)
                results["humidity"] = humidity_result
                
                if not humidity_result["compliant"]:
                    results["overall_compliance"] = False
                    results["violations"].append(humidity_result["violation"])
                    results["recommendations"].extend(humidity_result["recommendations"])
            
            # CO2评估
            if "co2" in measurements:
                co2 = measurements["co2"]
                co2_result = self._evaluate_co2(co2)
                results["co2"] = co2_result
                
                if not co2_result["compliant"]:
                    results["overall_compliance"] = False
                    results["violations"].append(co2_result["violation"])
                    results["recommendations"].extend(co2_result["recommendations"])
            
            # 计算总体合规分数
            results["compliance_score"] = self._calculate_compliance_score(results)
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
    
    def _evaluate_temperature(self, temperature: float) -> Dict[str, Any]:
        """评估温度合规性"""
        standards = self.building_standards["temperature"]
        
        result = {
            "value": temperature,
            "compliant": True,
            "level": "optimal",
            "recommendations": []
        }
        
        if temperature < standards["acceptable_range"]["min"]:
            result["compliant"] = False
            result["level"] = "too_cold"
            result["violation"] = f"Temperature {temperature}°C is below acceptable minimum of {standards['acceptable_range']['min']}°C"
            result["recommendations"] = [
                "Increase heating setpoint gradually",
                "Check for air leaks or insulation issues",
                "Consider zone-based temperature control"
            ]
        elif temperature > standards["acceptable_range"]["max"]:
            result["compliant"] = False
            result["level"] = "too_hot"
            result["violation"] = f"Temperature {temperature}°C exceeds acceptable maximum of {standards['acceptable_range']['max']}°C"
            result["recommendations"] = [
                "Increase cooling or reduce heating",
                "Improve ventilation to remove heat loads",
                "Consider solar heat gain reduction strategies"
            ]
        elif (temperature < standards["optimal_range"]["min"] or 
              temperature > standards["optimal_range"]["max"]):
            result["level"] = "acceptable"
            result["recommendations"] = [
                "Consider minor adjustment to improve occupant comfort and energy efficiency"
            ]
        
        return result
    
    def _evaluate_humidity(self, humidity: float) -> Dict[str, Any]:
        """评估湿度合规性"""
        standards = self.building_standards["humidity"]
        
        result = {
            "value": humidity,
            "compliant": True,
            "level": "optimal",
            "recommendations": []
        }
        
        if humidity < standards["acceptable_range"]["min"]:
            result["compliant"] = False
            result["level"] = "too_dry"
            result["violation"] = f"Humidity {humidity}%RH is below acceptable minimum of {standards['acceptable_range']['min']}%RH"
            result["recommendations"] = [
                "Increase humidification",
                "Check for excessive ventilation causing dryness",
                "Consider adding indoor plants or water features"
            ]
        elif humidity > standards["acceptable_range"]["max"]:
            result["compliant"] = False
            result["level"] = "too_humid"
            result["violation"] = f"Humidity {humidity}%RH exceeds acceptable maximum of {standards['acceptable_range']['max']}%RH"
            result["recommendations"] = [
                "Increase dehumidification",
                "Improve ventilation to remove moisture",
                "Check for water leaks or excessive moisture sources"
            ]
        elif humidity > standards["mold_prevention"]["max"]:
            result["recommendations"].append("Monitor for mold risk - humidity approaching critical levels")
        elif (humidity < standards["optimal_range"]["min"] or 
              humidity > standards["optimal_range"]["max"]):
            result["level"] = "acceptable"
        
        return result
    
    def _evaluate_co2(self, co2: float) -> Dict[str, Any]:
        """评估CO2合规性"""
        standards = self.building_standards["co2"]
        
        result = {
            "value": co2,
            "compliant": True,
            "recommendations": []
        }
        
        if co2 <= standards["excellent"]["max"]:
            result["level"] = "excellent"
        elif co2 <= standards["good"]["max"]:
            result["level"] = "good"
        elif co2 <= standards["acceptable"]["max"]:
            result["level"] = "acceptable"
            result["recommendations"] = [
                "Consider increasing fresh air ventilation",
                "Monitor occupancy levels and adjust ventilation accordingly"
            ]
        else:
            result["compliant"] = False
            result["level"] = "poor"
            result["violation"] = f"CO2 level {co2} ppm exceeds acceptable maximum of {standards['acceptable']['max']} ppm"
            result["recommendations"] = [
                "Immediately increase fresh air ventilation",
                "Check HVAC system operation and filters",
                "Reduce occupancy or increase space per person",
                "Consider demand-controlled ventilation system"
            ]
        
        return result
    
    def _calculate_compliance_score(self, results: Dict[str, Any]) -> float:
        """计算总体合规分数 (0-100)"""
        try:
            scores = []
            
            # 温度分数
            if "temperature" in results:
                temp_result = results["temperature"]
                if temp_result["level"] == "optimal":
                    scores.append(100)
                elif temp_result["level"] == "acceptable":
                    scores.append(80)
                else:
                    scores.append(40)
            
            # 湿度分数
            if "humidity" in results:
                humidity_result = results["humidity"]
                if humidity_result["level"] == "optimal":
                    scores.append(100)
                elif humidity_result["level"] == "acceptable":
                    scores.append(80)
                else:
                    scores.append(40)
            
            # CO2分数
            if "co2" in results:
                co2_result = results["co2"]
                if co2_result["level"] == "excellent":
                    scores.append(100)
                elif co2_result["level"] == "good":
                    scores.append(85)
                elif co2_result["level"] == "acceptable":
                    scores.append(70)
                else:
                    scores.append(30)
            
            if scores:
                return sum(scores) / len(scores)
            
        except Exception:
            pass
        
        return 0.0
    
    def get_seasonal_context(self, month: int, location: str = "sydney") -> Dict[str, Any]:
        """获取季节性上下文信息"""
        try:
            # 澳大利亚季节 (南半球)
            if month in [12, 1, 2]:
                season = "summer"
            elif month in [3, 4, 5]:
                season = "autumn"
            elif month in [6, 7, 8]:
                season = "winter"
            else:  # 9, 10, 11
                season = "spring"
            
            location_data = self.climate_zones.get(location.lower(), self.climate_zones["sydney"])
            
            return {
                "season": season,
                "climate_zone": location_data["zone"],
                "expected_conditions": location_data["typical_temp_range"].get(season, {}),
                "energy_context": {
                    "heating_season": season in ["winter", "autumn"],
                    "cooling_season": season in ["summer", "spring"],
                    "shoulder_season": season in ["autumn", "spring"]
                },
                "recommendations": self._get_seasonal_recommendations(season, location_data)
            }
            
        except Exception:
            return {"season": "unknown", "recommendations": []}
    
    def _get_seasonal_recommendations(self, season: str, location_data: Dict) -> List[str]:
        """获取季节性建议"""
        recommendations = []
        
        if season == "summer":
            recommendations.extend([
                "Increase cooling efficiency and reduce solar heat gain",
                "Monitor for higher cooling loads and adjust ventilation",
                "Consider natural ventilation during cooler periods"
            ])
        elif season == "winter":
            recommendations.extend([
                "Optimize heating systems and reduce heat loss",
                "Balance heating with adequate ventilation",
                "Monitor for lower humidity levels due to heating"
            ])
        elif season in ["autumn", "spring"]:
            recommendations.extend([
                "Take advantage of mild weather for natural ventilation",
                "Transition between heating and cooling modes efficiently",
                "Optimize mixed-mode operation"
            ])
        
        if location_data.get("humidity_category") == "high":
            recommendations.append("Pay special attention to humidity control and mold prevention")
        
        return recommendations
    
    def estimate_energy_cost_impact(self, measurements: Dict[str, float], 
                                  floor_area: float = 1000) -> Dict[str, Any]:
        """估算能源成本影响"""
        try:
            # 澳大利亚平均商业电费 (AU$/kWh)
            electricity_rate = 0.25
            
            # 估算基于测量值的能耗调整
            baseline_cost = floor_area * 150  # AU$/year/m² 基准能耗成本
            
            cost_impact = {
                "baseline_annual_cost": baseline_cost,
                "potential_savings": 0,
                "cost_penalties": 0,
                "recommendations": []
            }
            
            # 温度影响
            if "temperature" in measurements:
                temp = measurements["temperature"]
                optimal_range = self.building_standards["temperature"]["optimal_range"]
                
                if temp < optimal_range["min"]:
                    # 过冷 - 增加加热成本
                    deviation = optimal_range["min"] - temp
                    penalty = deviation * 0.08 * baseline_cost  # 每度8%成本增加
                    cost_impact["cost_penalties"] += penalty
                    cost_impact["recommendations"].append(f"Temperature too low: additional heating cost ~AU${penalty:.0f}/year")
                    
                elif temp > optimal_range["max"]:
                    # 过热 - 增加制冷成本
                    deviation = temp - optimal_range["max"]
                    penalty = deviation * 0.12 * baseline_cost  # 每度12%成本增加
                    cost_impact["cost_penalties"] += penalty
                    cost_impact["recommendations"].append(f"Temperature too high: additional cooling cost ~AU${penalty:.0f}/year")
            
            # CO2影响 (通风成本)
            if "co2" in measurements:
                co2 = measurements["co2"]
                if co2 > 1000:
                    # 高CO2需要增加通风
                    ventilation_penalty = (co2 - 800) / 1000 * 0.15 * baseline_cost
                    cost_impact["cost_penalties"] += ventilation_penalty
                    cost_impact["recommendations"].append(f"High CO2: increased ventilation cost ~AU${ventilation_penalty:.0f}/year")
                elif co2 < 600:
                    # 优秀空气质量可能节省健康相关成本
                    health_savings = 0.05 * baseline_cost
                    cost_impact["potential_savings"] += health_savings
                    cost_impact["recommendations"].append(f"Excellent air quality: potential health/productivity savings ~AU${health_savings:.0f}/year")
            
            cost_impact["net_impact"] = cost_impact["cost_penalties"] - cost_impact["potential_savings"]
            cost_impact["optimized_annual_cost"] = baseline_cost + cost_impact["net_impact"]
            
            return cost_impact
            
        except Exception as e:
            return {"error": str(e), "baseline_annual_cost": 0}