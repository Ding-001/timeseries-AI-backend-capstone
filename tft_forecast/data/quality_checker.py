"""
Data quality checker
Check data integrity, outliers, time continuity, etc.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Any
import logging
from datetime import datetime, timedelta
import sys
import os

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import QUALITY_CONFIG, FEATURE_CONFIG

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataQualityChecker:
    """Data quality checker"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化数据质量检查器
        
        Args:
            config: 质量检查配置
        """
        self.config = config or QUALITY_CONFIG
        self.feature_config = FEATURE_CONFIG
        self.target_columns = self.feature_config['target_columns']
        
        logger.info("Data Quality Checker initialized successfully")
    
    def check_data_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        执行完整的数据质量检查
        
        Args:
            df: 待检查的数据框
            
        Returns:
            Dict: 质量检查结果
        """
        logger.info("Starting data quality check...")
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "data_shape": df.shape,
            "checks": {}
        }
        
        # 1. 基本信息检查
        results["checks"]["basic_info"] = self._check_basic_info(df)
        
        # 2. 缺失值检查
        results["checks"]["missing_values"] = self._check_missing_values(df)
        
        # 3. 数据范围检查
        results["checks"]["value_ranges"] = self._check_value_ranges(df)
        
        # 4. 异常值检查
        results["checks"]["outliers"] = self._check_outliers(df)
        
        # 5. 时间连续性检查
        results["checks"]["time_continuity"] = self._check_time_continuity(df)
        
        # 6. 重复数据检查
        results["checks"]["duplicates"] = self._check_duplicates(df)
        
        # 7. 生成总体质量评分
        results["overall_score"] = self._calculate_quality_score(results["checks"])
        
        # 8. 生成建议
        results["recommendations"] = self._generate_recommendations(results["checks"])
        
        self._log_quality_summary(results)
        
        return results
    
    def _check_basic_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查基本信息"""
        info = {
            "total_records": len(df),
            "total_columns": len(df.columns),
            "memory_usage_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "time_range": {
                "start": df['timeslot'].min(),
                "end": df['timeslot'].max(),
                "duration_days": (df['timeslot'].max() - df['timeslot'].min()).days
            },
            "room_count": df['space_identifier'].nunique(),
            "rooms": df['space_identifier'].unique().tolist()
        }
        
        return info
    
    def _check_missing_values(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查缺失值"""
        missing_info = {}
        total_records = len(df)
        
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            missing_ratio = missing_count / total_records
            
            missing_info[col] = {
                "count": int(missing_count),
                "ratio": float(missing_ratio),
                "status": "ok" if missing_ratio < self.config["missing_threshold"] else "warning"
            }
        
        # 统计
        total_missing = sum(info["count"] for info in missing_info.values())
        critical_columns = [col for col, info in missing_info.items() 
                          if info["status"] == "warning"]
        
        return {
            "by_column": missing_info,
            "total_missing": total_missing,
            "critical_columns": critical_columns,
            "overall_status": "ok" if not critical_columns else "warning"
        }
    
    def _check_value_ranges(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查数值范围"""
        range_info = {}
        
        for col in self.target_columns:
            if col in df.columns:
                values = df[col].dropna()
                if len(values) == 0:
                    continue
                    
                min_val, max_val = values.min(), values.max()
                expected_range = self.config["value_ranges"].get(col, (None, None))
                
                status = "ok"
                if expected_range[0] is not None and min_val < expected_range[0]:
                    status = "warning"
                if expected_range[1] is not None and max_val > expected_range[1]:
                    status = "warning"
                
                range_info[col] = {
                    "min": float(min_val),
                    "max": float(max_val),
                    "expected_range": expected_range,
                    "status": status
                }
        
        return range_info
    
    def _check_outliers(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查异常值"""
        outlier_info = {}
        
        for col in self.target_columns:
            if col in df.columns:
                values = df[col].dropna()
                if len(values) == 0:
                    continue
                
                if self.config["outlier_method"] == "iqr":
                    q1 = values.quantile(0.25)
                    q3 = values.quantile(0.75)
                    iqr = q3 - q1
                    lower_bound = q1 - self.config["outlier_threshold"] * iqr
                    upper_bound = q3 + self.config["outlier_threshold"] * iqr
                    
                    outliers = values[(values < lower_bound) | (values > upper_bound)]
                    
                    outlier_info[col] = {
                        "count": len(outliers),
                        "ratio": len(outliers) / len(values),
                        "bounds": [float(lower_bound), float(upper_bound)],
                        "status": "ok" if len(outliers) / len(values) < 0.05 else "warning"
                    }
        
        return outlier_info
    
    def _check_time_continuity(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查时间连续性"""
        continuity_info = {}
        
        for room in df['space_identifier'].unique():
            room_data = df[df['space_identifier'] == room].sort_values('timeslot')
            
            if len(room_data) < 2:
                continue
            
            # 计算时间间隔
            time_diffs = room_data['timeslot'].diff().dropna()
            
            # 预期间隔是30分钟
            expected_interval = timedelta(minutes=30)
            
            # 找出间隔异常的位置
            gaps = time_diffs[time_diffs > expected_interval * self.config["time_gap_threshold"]]
            
            continuity_info[room] = {
                "total_records": len(room_data),
                "time_gaps": len(gaps),
                "max_gap_hours": float(gaps.max().total_seconds() / 3600) if len(gaps) > 0 else 0,
                "status": "ok" if len(gaps) == 0 else "warning"
            }
        
        return continuity_info
    
    def _check_duplicates(self, df: pd.DataFrame) -> Dict[str, Any]:
        """检查重复数据"""
        # 基于时间戳和房间的重复检查
        duplicates = df.duplicated(subset=['timeslot', 'space_identifier'], keep='first')
        duplicate_count = duplicates.sum()
        
        return {
            "count": int(duplicate_count),
            "ratio": float(duplicate_count / len(df)),
            "status": "ok" if duplicate_count == 0 else "warning"
        }
    
    def _calculate_quality_score(self, checks: Dict[str, Any]) -> float:
        """计算整体质量评分 (0-100)"""
        score = 100.0
        
        # 缺失值扣分
        if checks["missing_values"]["overall_status"] == "warning":
            score -= 20
        
        # 数值范围扣分
        range_warnings = sum(1 for info in checks["value_ranges"].values() 
                           if info["status"] == "warning")
        score -= range_warnings * 10
        
        # 异常值扣分
        outlier_warnings = sum(1 for info in checks["outliers"].values() 
                             if info["status"] == "warning")
        score -= outlier_warnings * 5
        
        # 时间连续性扣分
        continuity_warnings = sum(1 for info in checks["time_continuity"].values() 
                                if info["status"] == "warning")
        score -= continuity_warnings * 10
        
        # 重复数据扣分
        if checks["duplicates"]["status"] == "warning":
            score -= 15
        
        return max(0.0, score)
    
    def _generate_recommendations(self, checks: Dict[str, Any]) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        # 缺失值建议
        if checks["missing_values"]["critical_columns"]:
            recommendations.append(
                f"处理缺失值：{', '.join(checks['missing_values']['critical_columns'])}"
            )
        
        # 数值范围建议
        range_issues = [col for col, info in checks["value_ranges"].items() 
                       if info["status"] == "warning"]
        if range_issues:
            recommendations.append(f"检查数值范围异常：{', '.join(range_issues)}")
        
        # 异常值建议
        outlier_issues = [col for col, info in checks["outliers"].items() 
                         if info["status"] == "warning"]
        if outlier_issues:
            recommendations.append(f"处理异常值：{', '.join(outlier_issues)}")
        
        # 时间连续性建议
        continuity_issues = [room for room, info in checks["time_continuity"].items() 
                           if info["status"] == "warning"]
        if continuity_issues:
            recommendations.append(f"修复时间间隔：{', '.join(continuity_issues)}")
        
        # 重复数据建议
        if checks["duplicates"]["status"] == "warning":
            recommendations.append("清理重复数据")
        
        return recommendations
    
    def _log_quality_summary(self, results: Dict[str, Any]):
        """Log quality check summary"""
        logger.info("Data quality check completed")
        logger.info(f"   Data shape: {results['data_shape']}")
        logger.info(f"   Quality score: {results['overall_score']:.1f}/100")
        
        if results["recommendations"]:
            logger.warning("Issues found:")
            for rec in results["recommendations"]:
                logger.warning(f"   - {rec}")
        else:
            logger.info("Data quality is good")

def main():
    """Test data quality checker"""
    print("=== Data Quality Checker Test ===")
    
    # Import data loader
    from data_loader import IAQDataLoader
    
    # Load test data
    loader = IAQDataLoader()
    df = loader.load_data(days=7)  # Load 7 days data
    
    # Create quality checker
    checker = DataQualityChecker()
    
    # Execute quality check
    results = checker.check_data_quality(df)
    
    # Display results
    print(f"\\nQuality check results:")
    print(f"   Quality score: {results['overall_score']:.1f}/100")
    print(f"   Data shape: {results['data_shape']}")
    
    if results["recommendations"]:
        print(f"\\nImprovement recommendations:")
        for rec in results["recommendations"]:
            print(f"   - {rec}")
    else:
        print("\\nData quality is good")

if __name__ == "__main__":
    main()