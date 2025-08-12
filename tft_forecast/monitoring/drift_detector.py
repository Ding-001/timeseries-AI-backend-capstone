"""
数据漂移检测模块

该模块负责：
1. 检测输入数据的统计分布变化
2. 监控预测性能衰减
3. 触发模型重训练警告
4. 提供漂移分析报告
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import json
import os
from scipy import stats
import warnings

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DriftDetectionResult:
    """漂移检测结果数据类"""
    has_drift: bool
    drift_score: float  # 0-100，越高说明漂移越严重
    drift_features: List[str]  # 发生漂移的特征
    drift_severity: str  # 'low', 'medium', 'high'
    detection_time: datetime
    baseline_period: Tuple[datetime, datetime]
    current_period: Tuple[datetime, datetime]
    statistical_tests: Dict[str, Dict]
    recommendations: List[str]
    detailed_analysis: Dict[str, Any]

@dataclass
class DriftDetectionConfig:
    """漂移检测配置"""
    # 统计显著性水平
    significance_level: float = 0.05
    
    # 漂移阈值
    low_drift_threshold: float = 30.0
    medium_drift_threshold: float = 60.0
    high_drift_threshold: float = 80.0
    
    # 数据窗口配置
    baseline_days: int = 30
    comparison_days: int = 7
    min_samples: int = 100
    
    # 监控的特征
    monitored_features: List[str] = None
    
    # 性能监控
    performance_degradation_threshold: float = 0.15  # 15%性能下降
    
    def __post_init__(self):
        if self.monitored_features is None:
            self.monitored_features = ['co2', 'temperature', 'humidity', 'occupancy']

class DataDriftDetector:
    """数据漂移检测器"""
    
    def __init__(self, config: Optional[DriftDetectionConfig] = None):
        self.config = config or DriftDetectionConfig()
        self.logger = logger
        self._baseline_stats = {}
        self._performance_history = []
    
    def detect_drift(self, 
                    current_data: pd.DataFrame,
                    baseline_data: Optional[pd.DataFrame] = None,
                    reference_stats: Optional[Dict] = None) -> DriftDetectionResult:
        """
        检测数据漂移
        
        Args:
            current_data: 当前时间窗口的数据
            baseline_data: 基线数据（可选，如果提供将重新计算基线统计）
            reference_stats: 预计算的参考统计信息（可选）
            
        Returns:
            DriftDetectionResult: 漂移检测结果
        """
        try:
            self.logger.info("Starting data drift detection...")
            
            # 准备基线统计信息
            if baseline_data is not None:
                baseline_stats = self._compute_statistical_features(baseline_data)
                baseline_period = (baseline_data['timestamp'].min(), baseline_data['timestamp'].max())
            elif reference_stats is not None:
                baseline_stats = reference_stats
                baseline_period = (None, None)
            elif self._baseline_stats:
                baseline_stats = self._baseline_stats
                baseline_period = (None, None)
            else:
                raise ValueError("需要提供baseline_data、reference_stats或之前设置的基线统计")
            
            # 计算当前数据统计特征
            current_stats = self._compute_statistical_features(current_data)
            current_period = (current_data['timestamp'].min(), current_data['timestamp'].max())
            
            # 执行统计检验
            statistical_tests = self._perform_statistical_tests(
                baseline_stats, current_stats, baseline_data, current_data
            )
            
            # 计算漂移分数
            drift_score = self._calculate_drift_score(statistical_tests)
            
            # 确定漂移特征和严重程度
            drift_features = self._identify_drift_features(statistical_tests)
            drift_severity = self._determine_drift_severity(drift_score)
            
            # 生成建议
            recommendations = self._generate_recommendations(
                drift_score, drift_severity, drift_features, statistical_tests
            )
            
            # 详细分析
            detailed_analysis = self._generate_detailed_analysis(
                baseline_stats, current_stats, statistical_tests
            )
            
            result = DriftDetectionResult(
                has_drift=drift_score > self.config.low_drift_threshold,
                drift_score=drift_score,
                drift_features=drift_features,
                drift_severity=drift_severity,
                detection_time=datetime.now(),
                baseline_period=baseline_period,
                current_period=current_period,
                statistical_tests=statistical_tests,
                recommendations=recommendations,
                detailed_analysis=detailed_analysis
            )
            
            self.logger.info(f"Drift detection completed, drift score: {drift_score:.1f}")
            return result
            
        except Exception as e:
            self.logger.error(f"漂移检测过程中发生错误: {str(e)}")
            raise
    
    def _compute_statistical_features(self, data: pd.DataFrame) -> Dict[str, Dict]:
        """计算数据的统计特征"""
        stats_dict = {}
        
        for feature in self.config.monitored_features:
            if feature in data.columns:
                col_data = data[feature].dropna()
                
                if len(col_data) > 0:
                    stats_dict[feature] = {
                        'mean': col_data.mean(),
                        'std': col_data.std(),
                        'median': col_data.median(),
                        'min': col_data.min(),
                        'max': col_data.max(),
                        'q25': col_data.quantile(0.25),
                        'q75': col_data.quantile(0.75),
                        'skewness': col_data.skew(),
                        'kurtosis': col_data.kurtosis(),
                        'count': len(col_data),
                        'null_count': data[feature].isnull().sum(),
                        'unique_count': col_data.nunique()
                    }
                    
                    # 计算分位数
                    percentiles = [0.01, 0.05, 0.1, 0.9, 0.95, 0.99]
                    for p in percentiles:
                        stats_dict[feature][f'p{int(p*100)}'] = col_data.quantile(p)
        
        return stats_dict
    
    def _perform_statistical_tests(self, 
                                 baseline_stats: Dict, 
                                 current_stats: Dict,
                                 baseline_data: Optional[pd.DataFrame] = None,
                                 current_data: Optional[pd.DataFrame] = None) -> Dict[str, Dict]:
        """执行统计检验"""
        test_results = {}
        
        for feature in self.config.monitored_features:
            if feature in baseline_stats and feature in current_stats:
                feature_tests = {}
                
                # 1. 均值变化检测（标准化差异）
                baseline_mean = baseline_stats[feature]['mean']
                current_mean = current_stats[feature]['mean']
                baseline_std = baseline_stats[feature]['std']
                
                if baseline_std > 0:
                    mean_change = abs(current_mean - baseline_mean) / baseline_std
                    feature_tests['mean_change'] = {
                        'statistic': mean_change,
                        'threshold': 2.0,  # 2个标准差
                        'significant': mean_change > 2.0,
                        'baseline_value': baseline_mean,
                        'current_value': current_mean
                    }
                
                # 2. 方差变化检测
                baseline_var = baseline_stats[feature]['std'] ** 2
                current_var = current_stats[feature]['std'] ** 2
                
                if baseline_var > 0:
                    var_ratio = current_var / baseline_var
                    feature_tests['variance_change'] = {
                        'statistic': var_ratio,
                        'threshold_low': 0.5,  # 方差减少50%以上
                        'threshold_high': 2.0,  # 方差增加100%以上
                        'significant': var_ratio < 0.5 or var_ratio > 2.0,
                        'baseline_value': baseline_var,
                        'current_value': current_var
                    }
                
                # 3. 分布偏度变化
                baseline_skew = baseline_stats[feature]['skewness']
                current_skew = current_stats[feature]['skewness']
                skew_change = abs(current_skew - baseline_skew)
                
                feature_tests['skewness_change'] = {
                    'statistic': skew_change,
                    'threshold': 1.0,
                    'significant': skew_change > 1.0,
                    'baseline_value': baseline_skew,
                    'current_value': current_skew
                }
                
                # 4. 极值检测（基于分位数）
                baseline_q99 = baseline_stats[feature]['p99']
                baseline_q1 = baseline_stats[feature]['p1']
                current_max = current_stats[feature]['max']
                current_min = current_stats[feature]['min']
                
                extreme_high = current_max > baseline_q99 * 1.5
                extreme_low = current_min < baseline_q1 * 0.5 if baseline_q1 > 0 else False
                
                feature_tests['extreme_values'] = {
                    'has_extreme': extreme_high or extreme_low,
                    'extreme_high': extreme_high,
                    'extreme_low': extreme_low,
                    'current_max': current_max,
                    'current_min': current_min,
                    'baseline_q99': baseline_q99,
                    'baseline_q1': baseline_q1
                }
                
                # 5. 如果有原始数据，执行Kolmogorov-Smirnov检验
                if baseline_data is not None and current_data is not None:
                    if feature in baseline_data.columns and feature in current_data.columns:
                        baseline_sample = baseline_data[feature].dropna()
                        current_sample = current_data[feature].dropna()
                        
                        if len(baseline_sample) > 20 and len(current_sample) > 20:
                            try:
                                ks_stat, ks_pvalue = stats.ks_2samp(baseline_sample, current_sample)
                                feature_tests['ks_test'] = {
                                    'statistic': ks_stat,
                                    'p_value': ks_pvalue,
                                    'significant': ks_pvalue < self.config.significance_level,
                                    'threshold': self.config.significance_level
                                }
                            except Exception as e:
                                self.logger.warning(f"KS检验失败 {feature}: {str(e)}")
                
                test_results[feature] = feature_tests
        
        return test_results
    
    def _calculate_drift_score(self, statistical_tests: Dict[str, Dict]) -> float:
        """计算综合漂移分数"""
        total_score = 0.0
        total_weight = 0.0
        
        # 测试权重
        test_weights = {
            'mean_change': 0.3,
            'variance_change': 0.25,
            'skewness_change': 0.15,
            'extreme_values': 0.15,
            'ks_test': 0.15
        }
        
        for feature, feature_tests in statistical_tests.items():
            feature_score = 0.0
            feature_weight = 0.0
            
            for test_name, test_result in feature_tests.items():
                weight = test_weights.get(test_name, 0.1)
                
                if test_name == 'mean_change':
                    # 均值变化转换为0-100分数
                    score = min(100, (test_result['statistic'] / 3.0) * 100)
                    if test_result['significant']:
                        score = max(score, 70)
                        
                elif test_name == 'variance_change':
                    # 方差变化转换为0-100分数
                    ratio = test_result['statistic']
                    if ratio < 1:
                        score = (1 - ratio) * 100
                    else:
                        score = min(100, (ratio - 1) * 50)
                    if test_result['significant']:
                        score = max(score, 60)
                        
                elif test_name == 'skewness_change':
                    # 偏度变化转换为0-100分数
                    score = min(100, (test_result['statistic'] / 2.0) * 100)
                    if test_result['significant']:
                        score = max(score, 50)
                        
                elif test_name == 'extreme_values':
                    # 极值检测转换为0-100分数
                    score = 80 if test_result['has_extreme'] else 10
                    
                elif test_name == 'ks_test':
                    # KS检验转换为0-100分数
                    p_value = test_result['p_value']
                    if p_value < 0.001:
                        score = 90
                    elif p_value < 0.01:
                        score = 70
                    elif p_value < 0.05:
                        score = 50
                    else:
                        score = (1 - p_value) * 30
                
                else:
                    score = 0
                
                feature_score += score * weight
                feature_weight += weight
            
            if feature_weight > 0:
                total_score += (feature_score / feature_weight) * (1.0 / len(statistical_tests))
                total_weight += 1.0 / len(statistical_tests)
        
        return min(100.0, total_score if total_weight > 0 else 0.0)
    
    def _identify_drift_features(self, statistical_tests: Dict[str, Dict]) -> List[str]:
        """识别发生漂移的特征"""
        drift_features = []
        
        for feature, feature_tests in statistical_tests.items():
            has_significant_drift = False
            
            for test_name, test_result in feature_tests.items():
                if test_name in ['mean_change', 'variance_change', 'skewness_change']:
                    if test_result.get('significant', False):
                        has_significant_drift = True
                        break
                elif test_name == 'extreme_values':
                    if test_result.get('has_extreme', False):
                        has_significant_drift = True
                        break
                elif test_name == 'ks_test':
                    if test_result.get('significant', False):
                        has_significant_drift = True
                        break
            
            if has_significant_drift:
                drift_features.append(feature)
        
        return drift_features
    
    def _determine_drift_severity(self, drift_score: float) -> str:
        """确定漂移严重程度"""
        if drift_score >= self.config.high_drift_threshold:
            return 'high'
        elif drift_score >= self.config.medium_drift_threshold:
            return 'medium'
        elif drift_score >= self.config.low_drift_threshold:
            return 'low'
        else:
            return 'none'
    
    def _generate_recommendations(self, 
                                drift_score: float, 
                                drift_severity: str,
                                drift_features: List[str],
                                statistical_tests: Dict) -> List[str]:
        """生成建议"""
        recommendations = []
        
        if drift_severity == 'high':
            recommendations.append("🔴 检测到严重数据漂移，建议立即重新训练模型")
            recommendations.append("🔴 建议暂停自动预测，启用人工审核")
            recommendations.append("🔴 检查数据采集系统是否存在问题")
            
        elif drift_severity == 'medium':
            recommendations.append("🟡 检测到中等程度数据漂移，建议计划模型重训练")
            recommendations.append("🟡 增加预测结果的质量监控频率")
            recommendations.append("🟡 分析数据变化的根本原因")
            
        elif drift_severity == 'low':
            recommendations.append("🟢 检测到轻微数据漂移，继续监控")
            recommendations.append("🟢 考虑在下次定期维护时重新训练模型")
            
        # 针对特定特征的建议
        if 'co2' in drift_features:
            recommendations.append("💨 CO2数据发生漂移，检查通风系统或传感器")
        if 'temperature' in drift_features:
            recommendations.append("Temperature data drift detected, check HVAC system or sensors")
        if 'humidity' in drift_features:
            recommendations.append("💧 湿度数据发生漂移，检查湿度控制系统或传感器")
        if 'occupancy' in drift_features:
            recommendations.append("👥 占用率数据发生漂移，检查人员流动模式变化")
        
        return recommendations
    
    def _generate_detailed_analysis(self, 
                                  baseline_stats: Dict, 
                                  current_stats: Dict,
                                  statistical_tests: Dict) -> Dict[str, Any]:
        """生成详细分析"""
        analysis = {
            'summary': {},
            'feature_analysis': {},
            'risk_assessment': {}
        }
        
        # 总体摘要
        total_features = len(self.config.monitored_features)
        drift_features = len([f for f in statistical_tests.keys() 
                            if any(test.get('significant', False) for test in statistical_tests[f].values())])
        
        analysis['summary'] = {
            'total_features_monitored': total_features,
            'features_with_drift': drift_features,
            'drift_ratio': drift_features / total_features if total_features > 0 else 0
        }
        
        # 特征级分析
        for feature in statistical_tests.keys():
            if feature in baseline_stats and feature in current_stats:
                baseline_stat = baseline_stats[feature]
                current_stat = current_stats[feature]
                
                analysis['feature_analysis'][feature] = {
                    'mean_change_pct': ((current_stat['mean'] - baseline_stat['mean']) / 
                                      baseline_stat['mean'] * 100) if baseline_stat['mean'] != 0 else 0,
                    'std_change_pct': ((current_stat['std'] - baseline_stat['std']) / 
                                     baseline_stat['std'] * 100) if baseline_stat['std'] != 0 else 0,
                    'range_expansion': {
                        'baseline_range': baseline_stat['max'] - baseline_stat['min'],
                        'current_range': current_stat['max'] - current_stat['min']
                    }
                }
        
        # 风险评估
        analysis['risk_assessment'] = {
            'immediate_action_required': drift_features > total_features * 0.5,
            'model_performance_at_risk': drift_features > 0,
            'business_impact_level': 'high' if drift_features > total_features * 0.3 else 'medium' if drift_features > 0 else 'low'
        }
        
        return analysis
    
    def save_baseline_stats(self, data: pd.DataFrame, filepath: str = None) -> str:
        """保存基线统计信息"""
        baseline_stats = self._compute_statistical_features(data)
        self._baseline_stats = baseline_stats
        
        if filepath is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            os.makedirs('monitoring/baselines', exist_ok=True)
            filepath = f'monitoring/baselines/baseline_stats_{timestamp}.json'
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(baseline_stats, f, ensure_ascii=False, indent=2, default=str)
        
        self.logger.info(f"基线统计信息已保存到: {filepath}")
        return filepath
    
    def load_baseline_stats(self, filepath: str) -> Dict:
        """加载基线统计信息"""
        with open(filepath, 'r', encoding='utf-8') as f:
            baseline_stats = json.load(f)
        
        self._baseline_stats = baseline_stats
        self.logger.info(f"基线统计信息已从 {filepath} 加载")
        return baseline_stats
    
    def generate_drift_report(self, result: DriftDetectionResult) -> str:
        """生成漂移检测报告"""
        report = []
        report.append("="*60)
        report.append("数据漂移检测报告")
        report.append("="*60)
        report.append(f"检测时间: {result.detection_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"漂移状态: {'🔴 检测到漂移' if result.has_drift else '🟢 无漂移'}")
        report.append(f"漂移分数: {result.drift_score:.1f}/100")
        report.append(f"严重程度: {result.drift_severity.upper()}")
        report.append("")
        
        if result.drift_features:
            report.append("Drift features:")
            for feature in result.drift_features:
                report.append(f"  - {feature}")
            report.append("")
        
        if result.recommendations:
            report.append("Recommended actions:")
            for rec in result.recommendations:
                report.append(f"  {rec}")
            report.append("")
        
        # 详细统计测试结果
        report.append("Statistical test details:")
        for feature, tests in result.statistical_tests.items():
            report.append(f"\n{feature.upper()}:")
            for test_name, test_result in tests.items():
                if test_name == 'mean_change':
                    status = "⚠️" if test_result['significant'] else "✅"
                    report.append(f"  {status} 均值变化: {test_result['statistic']:.2f}σ "
                                f"({test_result['baseline_value']:.2f} → {test_result['current_value']:.2f})")
                elif test_name == 'variance_change':
                    status = "⚠️" if test_result['significant'] else "✅"
                    report.append(f"  {status} 方差变化: {test_result['statistic']:.2f}x")
                elif test_name == 'ks_test':
                    status = "⚠️" if test_result['significant'] else "✅"
                    report.append(f"  {status} 分布检验: p={test_result['p_value']:.4f}")
        
        report.append("\n" + "="*60)
        
        return "\n".join(report)

# 使用示例
if __name__ == "__main__":
    # 创建漂移检测器
    config = DriftDetectionConfig(
        significance_level=0.05,
        low_drift_threshold=25.0,
        medium_drift_threshold=50.0,
        high_drift_threshold=75.0
    )
    detector = DataDriftDetector(config)
    
    # 生成示例数据
    baseline_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-06-01', periods=1000, freq='30min'),
        'room_id': [1] * 1000,
        'co2': np.random.normal(800, 100, 1000),
        'temperature': np.random.normal(23, 2, 1000),
        'humidity': np.random.normal(50, 10, 1000),
        'occupancy': np.random.normal(2, 0.5, 1000)
    })
    
    # 当前数据（模拟漂移）
    current_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-15', periods=200, freq='30min'),
        'room_id': [1] * 200,
        'co2': np.random.normal(950, 150, 200),  # 均值和方差都增加
        'temperature': np.random.normal(23, 2, 200),  # 无变化
        'humidity': np.random.normal(40, 8, 200),  # 均值减少
        'occupancy': np.random.normal(2, 0.5, 200)  # 无变化
    })
    
    # 执行漂移检测
    result = detector.detect_drift(current_data, baseline_data)
    
    # 生成报告
    report = detector.generate_drift_report(result)
    print(report)