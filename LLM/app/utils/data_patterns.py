"""
Data Pattern Analyzer - 数据模式分析器
负责分析时间序列数据中的模式和趋势
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import statistics


class DataPatternAnalyzer:
    """
    数据模式分析器
    用于发现时间序列数据中的隐藏模式、周期性和异常
    """
    
    def __init__(self):
        self.pattern_cache = {}
        
    def analyze_temporal_patterns(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """分析时间模式"""
        try:
            if "timestamps" not in data or "values" not in data:
                return {"patterns": [], "confidence": 0.0}
            
            timestamps = data["timestamps"]
            values = data["values"]
            
            if len(timestamps) != len(values) or len(values) < 10:
                return {"patterns": [], "confidence": 0.0}
            
            patterns = {}
            
            # 检测日内模式
            patterns["daily"] = self._detect_daily_patterns(timestamps, values)
            
            # 检测周模式
            patterns["weekly"] = self._detect_weekly_patterns(timestamps, values)
            
            # 检测趋势
            patterns["trend"] = self._detect_trend(values)
            
            # 检测周期性
            patterns["cyclical"] = self._detect_cyclical_patterns(values)
            
            return {
                "patterns": patterns,
                "confidence": self._calculate_pattern_confidence(patterns)
            }
            
        except Exception as e:
            return {"patterns": [], "confidence": 0.0, "error": str(e)}
    
    def _detect_daily_patterns(self, timestamps: List, values: List) -> Dict[str, Any]:
        """检测日内模式"""
        try:
            # 简化实现：按小时分组
            hourly_data = {}
            for i, ts in enumerate(timestamps):
                if isinstance(ts, str):
                    # 尝试解析时间字符串
                    try:
                        dt = pd.to_datetime(ts)
                        hour = dt.hour
                    except:
                        hour = i % 24  # 简化处理
                else:
                    hour = i % 24
                
                if hour not in hourly_data:
                    hourly_data[hour] = []
                hourly_data[hour].append(values[i])
            
            # 计算每小时的平均值
            hourly_avg = {}
            for hour, vals in hourly_data.items():
                if vals:
                    hourly_avg[hour] = statistics.mean(vals)
            
            # 找出峰值和低谷
            if hourly_avg:
                max_hour = max(hourly_avg, key=hourly_avg.get)
                min_hour = min(hourly_avg, key=hourly_avg.get)
                
                return {
                    "peak_hour": max_hour,
                    "low_hour": min_hour,
                    "peak_value": hourly_avg[max_hour],
                    "low_value": hourly_avg[min_hour],
                    "hourly_averages": hourly_avg,
                    "confidence": 0.8
                }
            
        except Exception:
            pass
            
        return {"confidence": 0.0}
    
    def _detect_weekly_patterns(self, timestamps: List, values: List) -> Dict[str, Any]:
        """检测周模式"""
        try:
            # 简化实现：假设数据按天排列
            daily_data = {}
            for i, val in enumerate(values):
                day = i % 7  # 0=Monday, 6=Sunday
                if day not in daily_data:
                    daily_data[day] = []
                daily_data[day].append(val)
            
            # 计算每天的平均值
            daily_avg = {}
            for day, vals in daily_data.items():
                if vals:
                    daily_avg[day] = statistics.mean(vals)
            
            if daily_avg:
                weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                
                return {
                    "daily_averages": {weekdays[day]: avg for day, avg in daily_avg.items()},
                    "confidence": 0.7
                }
                
        except Exception:
            pass
            
        return {"confidence": 0.0}
    
    def _detect_trend(self, values: List) -> Dict[str, Any]:
        """检测整体趋势"""
        try:
            if len(values) < 3:
                return {"trend": "insufficient_data", "confidence": 0.0}
            
            # 简单线性回归检测趋势
            x = list(range(len(values)))
            n = len(values)
            
            sum_x = sum(x)
            sum_y = sum(values)
            sum_xy = sum(x[i] * values[i] for i in range(n))
            sum_x2 = sum(xi * xi for xi in x)
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            
            if slope > 0.1:
                trend = "increasing"
            elif slope < -0.1:
                trend = "decreasing"
            else:
                trend = "stable"
            
            # 计算R²作为置信度指标
            y_mean = statistics.mean(values)
            ss_tot = sum((yi - y_mean) ** 2 for yi in values)
            
            if ss_tot > 0:
                intercept = (sum_y - slope * sum_x) / n
                predicted = [slope * xi + intercept for xi in x]
                ss_res = sum((values[i] - predicted[i]) ** 2 for i in range(n))
                r_squared = 1 - (ss_res / ss_tot)
                confidence = max(0.0, min(1.0, r_squared))
            else:
                confidence = 0.0
            
            return {
                "trend": trend,
                "slope": slope,
                "confidence": confidence
            }
            
        except Exception:
            return {"trend": "unknown", "confidence": 0.0}
    
    def _detect_cyclical_patterns(self, values: List) -> Dict[str, Any]:
        """检测周期性模式"""
        try:
            if len(values) < 10:
                return {"cyclical": False, "confidence": 0.0}
            
            # 简化的周期检测：计算自相关
            max_lag = min(len(values) // 4, 50)
            autocorrs = []
            
            for lag in range(1, max_lag + 1):
                if len(values) > lag:
                    corr = self._calculate_autocorrelation(values, lag)
                    autocorrs.append((lag, corr))
            
            # 找到最大自相关
            if autocorrs:
                best_lag, best_corr = max(autocorrs, key=lambda x: abs(x[1]))
                
                if abs(best_corr) > 0.3:  # 阈值
                    return {
                        "cyclical": True,
                        "period": best_lag,
                        "correlation": best_corr,
                        "confidence": abs(best_corr)
                    }
            
        except Exception:
            pass
            
        return {"cyclical": False, "confidence": 0.0}
    
    def _calculate_autocorrelation(self, values: List, lag: int) -> float:
        """计算自相关系数"""
        try:
            if len(values) <= lag:
                return 0.0
            
            n = len(values) - lag
            if n <= 1:
                return 0.0
            
            mean_val = statistics.mean(values)
            
            numerator = sum((values[i] - mean_val) * (values[i + lag] - mean_val) for i in range(n))
            denominator = sum((values[i] - mean_val) ** 2 for i in range(len(values)))
            
            if denominator == 0:
                return 0.0
            
            return numerator / denominator
            
        except Exception:
            return 0.0
    
    def _calculate_pattern_confidence(self, patterns: Dict) -> float:
        """计算整体模式置信度"""
        try:
            confidences = []
            
            for pattern_type, pattern_data in patterns.items():
                if isinstance(pattern_data, dict) and "confidence" in pattern_data:
                    confidences.append(pattern_data["confidence"])
            
            if confidences:
                return statistics.mean(confidences)
            
        except Exception:
            pass
            
        return 0.0
    
    def detect_anomalies(self, values: List, threshold: float = 2.0) -> List[Dict]:
        """检测异常值"""
        anomalies = []
        
        try:
            if len(values) < 3:
                return anomalies
            
            mean_val = statistics.mean(values)
            std_val = statistics.stdev(values) if len(values) > 1 else 0
            
            if std_val == 0:
                return anomalies
            
            for i, val in enumerate(values):
                z_score = abs(val - mean_val) / std_val
                if z_score > threshold:
                    anomalies.append({
                        "index": i,
                        "value": val,
                        "z_score": z_score,
                        "severity": "high" if z_score > 3.0 else "medium"
                    })
            
        except Exception:
            pass
            
        return anomalies