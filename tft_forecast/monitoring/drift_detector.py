"""
Data drift detection module

This module is responsible for:
1. Detecting statistical distribution changes in input data
2. Monitoring prediction performance degradation
3. Triggering model retraining alerts
4. Providing drift analysis reports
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

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DriftDetectionResult:
    """Drift detection result data class"""
    has_drift: bool
    drift_score: float  # 0-100, higher means more severe drift
    drift_features: List[str]  # Features experiencing drift
    drift_severity: str  # 'low', 'medium', 'high'
    detection_time: datetime
    baseline_period: Tuple[datetime, datetime]
    current_period: Tuple[datetime, datetime]
    statistical_tests: Dict[str, Dict]
    recommendations: List[str]
    detailed_analysis: Dict[str, Any]

@dataclass
class DriftDetectionConfig:
    """Drift detection configuration"""
    # Statistical significance level
    significance_level: float = 0.05
    
    # Drift thresholds
    low_drift_threshold: float = 30.0
    medium_drift_threshold: float = 60.0
    high_drift_threshold: float = 80.0
    
    # Data window configuration
    baseline_days: int = 30
    comparison_days: int = 7
    min_samples: int = 100
    
    # Monitored features
    monitored_features: List[str] = None
    
    # Performance monitoring
    performance_degradation_threshold: float = 0.15  # 15% performance degradation
    
    def __post_init__(self):
        if self.monitored_features is None:
            self.monitored_features = ['co2', 'temperature', 'humidity', 'occupancy']

class DataDriftDetector:
    """Data drift detector"""
    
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
        detect data drift
        
        Args:
            current_data: current time window data
            baseline_data: baseline data (optional, if provided, recalculate baseline statistics)
            reference_stats: pre-calculated reference statistics (optional)
            
        Returns:
            DriftDetectionResult: drift detection result
        """
        try:
            self.logger.info("Starting data drift detection...")
            
            # prepare baseline statistics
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
                raise ValueError("Need to provide baseline_data, reference_stats or previous baseline statistics")
            
            # calculate current data statistical features
            current_stats = self._compute_statistical_features(current_data)
            current_period = (current_data['timestamp'].min(), current_data['timestamp'].max())
            
            # perform statistical tests
            statistical_tests = self._perform_statistical_tests(
                baseline_stats, current_stats, baseline_data, current_data
            )
            
            # calculate drift score
            drift_score = self._calculate_drift_score(statistical_tests)
            
            # determine drift features and severity
            drift_features = self._identify_drift_features(statistical_tests)
            drift_severity = self._determine_drift_severity(drift_score)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                drift_score, drift_severity, drift_features, statistical_tests
            )
            
            # Detailed analysis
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
            self.logger.error(f"Error during drift detection: {str(e)}")
            raise
    
    def _compute_statistical_features(self, data: pd.DataFrame) -> Dict[str, Dict]:
        """calculate statistical features of data"""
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
                    
                    # calculate percentiles
                    percentiles = [0.01, 0.05, 0.1, 0.9, 0.95, 0.99]
                    for p in percentiles:
                        stats_dict[feature][f'p{int(p*100)}'] = col_data.quantile(p)
        
        return stats_dict
    
    def _perform_statistical_tests(self, 
                                 baseline_stats: Dict, 
                                 current_stats: Dict,
                                 baseline_data: Optional[pd.DataFrame] = None,
                                 current_data: Optional[pd.DataFrame] = None) -> Dict[str, Dict]:
        """perform statistical tests"""
        test_results = {}
        
        for feature in self.config.monitored_features:
            if feature in baseline_stats and feature in current_stats:
                feature_tests = {}
                
                # 1. mean change detection (standardized difference)
                baseline_mean = baseline_stats[feature]['mean']
                current_mean = current_stats[feature]['mean']
                baseline_std = baseline_stats[feature]['std']
                
                if baseline_std > 0:
                    mean_change = abs(current_mean - baseline_mean) / baseline_std
                    feature_tests['mean_change'] = {
                        'statistic': mean_change,
                        'threshold': 2.0,  # 2 standard deviations
                        'significant': mean_change > 2.0,
                        'baseline_value': baseline_mean,
                        'current_value': current_mean
                    }
                
                # 2. variance change detection
                baseline_var = baseline_stats[feature]['std'] ** 2
                current_var = current_stats[feature]['std'] ** 2
                
                if baseline_var > 0:
                    var_ratio = current_var / baseline_var
                    feature_tests['variance_change'] = {
                        'statistic': var_ratio,
                        'threshold_low': 0.5,  # variance decrease by more than 50%
                        'threshold_high': 2.0,  # variance increase by more than 100%
                        'significant': var_ratio < 0.5 or var_ratio > 2.0,
                        'baseline_value': baseline_var,
                        'current_value': current_var
                    }
                
                # 3. distribution skew change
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
                
                # 4. extreme value detection (based on percentiles)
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
                
                # 5. if there is original data, perform Kolmogorov-Smirnov test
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
                                self.logger.warning(f"KS test failed {feature}: {str(e)}")
                
                test_results[feature] = feature_tests
        
        return test_results
    
    def _calculate_drift_score(self, statistical_tests: Dict[str, Dict]) -> float:
        """calculate comprehensive drift score"""
        total_score = 0.0
        total_weight = 0.0
        
        # test weights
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
                    # mean change converted to 0-100 score
                    score = min(100, (test_result['statistic'] / 3.0) * 100)
                    if test_result['significant']:
                        score = max(score, 70)
                        
                elif test_name == 'variance_change':
                    # variance change converted to 0-100 score
                    ratio = test_result['statistic']
                    if ratio < 1:
                        score = (1 - ratio) * 100
                    else:
                        score = min(100, (ratio - 1) * 50)
                    if test_result['significant']:
                        score = max(score, 60)
                        
                elif test_name == 'skewness_change':
                    # skew change converted to 0-100 score
                    score = min(100, (test_result['statistic'] / 2.0) * 100)
                    if test_result['significant']:
                        score = max(score, 50)
                        
                elif test_name == 'extreme_values':
                    # extreme value detection converted to 0-100 score
                    score = 80 if test_result['has_extreme'] else 10
                    
                elif test_name == 'ks_test':
                    # KS test converted to 0-100 score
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
        """identify features with drift"""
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
        """determine drift severity"""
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
        """generate recommendations"""
        recommendations = []
        
        if drift_severity == 'high':
            recommendations.append("Detected severe data drift, suggest immediately retrain model")
            recommendations.append("Suggest pausing automatic prediction, enable manual review")
            recommendations.append("Check if the data collection system has issues")
            
        elif drift_severity == 'medium':
            recommendations.append("Detected medium data drift, suggest plan model retraining")
            recommendations.append("Increase quality monitoring frequency of prediction results")
            recommendations.append("Analyze the root cause of data changes")
            
        elif drift_severity == 'low':
            recommendations.append("Detected low data drift, continue monitoring")
            recommendations.append("Consider retraining model during next scheduled maintenance")
            
        # recommendations for specific features
        if 'co2' in drift_features:
            recommendations.append("CO2 data drift detected, check HVAC system or sensors")
        if 'temperature' in drift_features:
            recommendations.append("Temperature data drift detected, check HVAC system or sensors")
        if 'humidity' in drift_features:
            recommendations.append("Humidity data drift detected, check humidity control system or sensors")
        if 'occupancy' in drift_features:
            recommendations.append("Occupancy data drift detected, check people flow pattern changes")
        
        return recommendations
    
    def _generate_detailed_analysis(self, 
                                  baseline_stats: Dict, 
                                  current_stats: Dict,
                                  statistical_tests: Dict) -> Dict[str, Any]:
        """generate detailed analysis"""
        analysis = {
            'summary': {},
            'feature_analysis': {},
            'risk_assessment': {}
        }
        
        # overall summary
        total_features = len(self.config.monitored_features)
        drift_features = len([f for f in statistical_tests.keys() 
                            if any(test.get('significant', False) for test in statistical_tests[f].values())])
        
        analysis['summary'] = {
            'total_features_monitored': total_features,
            'features_with_drift': drift_features,
            'drift_ratio': drift_features / total_features if total_features > 0 else 0
        }
        
        # feature-level analysis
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
        
        # risk assessment
        analysis['risk_assessment'] = {
            'immediate_action_required': drift_features > total_features * 0.5,
            'model_performance_at_risk': drift_features > 0,
            'business_impact_level': 'high' if drift_features > total_features * 0.3 else 'medium' if drift_features > 0 else 'low'
        }
        
        return analysis
    
    def save_baseline_stats(self, data: pd.DataFrame, filepath: str = None) -> str:
        """save baseline statistics"""
        baseline_stats = self._compute_statistical_features(data)
        self._baseline_stats = baseline_stats
        
        if filepath is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            os.makedirs('monitoring/baselines', exist_ok=True)
            filepath = f'monitoring/baselines/baseline_stats_{timestamp}.json'
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(baseline_stats, f, ensure_ascii=False, indent=2, default=str)
        
        self.logger.info(f"Baseline statistics saved to: {filepath}")
        return filepath
    
    def load_baseline_stats(self, filepath: str) -> Dict:
        """load baseline statistics"""
        with open(filepath, 'r', encoding='utf-8') as f:
            baseline_stats = json.load(f)
        
        self._baseline_stats = baseline_stats
        self.logger.info(f"Baseline statistics loaded from {filepath}")
        return baseline_stats
    
    def generate_drift_report(self, result: DriftDetectionResult) -> str:
        """generate drift detection report"""
        report = []
        report.append("="*60)
        report.append("Data drift detection report")
        report.append("="*60)
        report.append(f"Detection time: {result.detection_time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Drift status: {'Detected drift' if result.has_drift else 'No drift'}")
        report.append(f"Drift score: {result.drift_score:.1f}/100")
        report.append(f"Severity: {result.drift_severity.upper()}")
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
        
        # detailed statistical test results
        report.append("Statistical test details:")
        for feature, tests in result.statistical_tests.items():
            report.append(f"\n{feature.upper()}:")
            for test_name, test_result in tests.items():
                if test_name == 'mean_change':
                    status = "WARNING" if test_result['significant'] else "OK"
                    report.append(f"  {status} Mean change: {test_result['statistic']:.2f}σ "
                                f"({test_result['baseline_value']:.2f} → {test_result['current_value']:.2f})")
                elif test_name == 'variance_change':
                    status = "WARNING" if test_result['significant'] else "OK"
                    report.append(f"  {status} Variance change: {test_result['statistic']:.2f}x")
                elif test_name == 'ks_test':
                    status = "WARNING" if test_result['significant'] else "OK"
                    report.append(f"  {status} Distribution test: p={test_result['p_value']:.4f}")
        
        report.append("\n" + "="*60)
        
        return "\n".join(report)

# Usage example
if __name__ == "__main__":
    # create drift detector
    config = DriftDetectionConfig(
        significance_level=0.05,
        low_drift_threshold=25.0,
        medium_drift_threshold=50.0,
        high_drift_threshold=75.0
    )
    detector = DataDriftDetector(config)
    
    # generate example data
    baseline_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-06-01', periods=1000, freq='30min'),
        'room_id': [1] * 1000,
        'co2': np.random.normal(800, 100, 1000),
        'temperature': np.random.normal(23, 2, 1000),
        'humidity': np.random.normal(50, 10, 1000),
        'occupancy': np.random.normal(2, 0.5, 1000)
    })
    
    # current data (simulated drift)
    current_data = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-15', periods=200, freq='30min'),
        'room_id': [1] * 200,
        'co2': np.random.normal(950, 150, 200),  # mean and variance increase
        'temperature': np.random.normal(23, 2, 200),  # no change
        'humidity': np.random.normal(40, 8, 200),  # mean decrease
        'occupancy': np.random.normal(2, 0.5, 200)  # no change
    })
    
    # perform drift detection
    result = detector.detect_drift(current_data, baseline_data)
    
    # generate report
    report = detector.generate_drift_report(result)
    print(report)