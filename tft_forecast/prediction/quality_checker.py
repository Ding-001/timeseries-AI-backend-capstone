"""
Prediction quality checking and business rule validation module

This module is responsible for:
1. Validating prediction result data quality
2. Applying business rule checks
3. Detecting outliers and unreasonable predictions
4. Providing prediction confidence assessment
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import warnings

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class QualityCheckResult:
    """Quality check result data class"""
    passed: bool
    confidence_score: float  # 0-100
    warnings: List[str]
    errors: List[str]
    business_rule_violations: List[str]
    quality_metrics: Dict[str, float]

@dataclass
class BusinessRules:
    """Business rules configuration"""
    # Environmental parameter reasonable ranges
    co2_range: Tuple[float, float] = (300, 2000)  # ppm
    temperature_range: Tuple[float, float] = (15, 35)  # °C
    humidity_range: Tuple[float, float] = (20, 80)  # %
    occupancy_range: Tuple[float, float] = (0, 10)  # Number of people
    
    # Change rate limits (maximum change per hour)
    co2_max_hourly_change: float = 200  # ppm/h
    temperature_max_hourly_change: float = 5  # °C/h
    humidity_max_hourly_change: float = 20  # %/h
    occupancy_max_hourly_change: float = 5  # people/h
    
    # Comfort standards
    comfort_temperature_range: Tuple[float, float] = (20, 26)  # °C
    comfort_humidity_range: Tuple[float, float] = (30, 70)  # %
    comfort_co2_threshold: float = 1000  # ppm

class PredictionQualityChecker:
    """Prediction quality checker"""
    
    def __init__(self, business_rules: Optional[BusinessRules] = None):
        self.business_rules = business_rules or BusinessRules()
        self.logger = logger
        
    def check_prediction_quality(self, 
                                predictions: pd.DataFrame,
                                historical_data: Optional[pd.DataFrame] = None) -> QualityCheckResult:
        """
        Comprehensive prediction quality check
        
        Args:
            predictions: Prediction results DataFrame
            historical_data: Historical data for trend analysis
            
        Returns:
            QualityCheckResult: Check results
        """
        warnings_list = []
        errors = []
        business_violations = []
        quality_metrics = {}
        
        try:
            # 1. Data completeness check
            completeness_result = self._check_data_completeness(predictions)
            if not completeness_result['passed']:
                errors.extend(completeness_result['errors'])
            quality_metrics.update(completeness_result['metrics'])
            
            # 2. Numerical range check
            range_result = self._check_value_ranges(predictions)
            if not range_result['passed']:
                business_violations.extend(range_result['violations'])
            quality_metrics.update(range_result['metrics'])
            
            # 3. Change rate check
            change_rate_result = self._check_change_rates(predictions)
            if change_rate_result['warnings']:
                warnings_list.extend(change_rate_result['warnings'])
            quality_metrics.update(change_rate_result['metrics'])
            
            # 4. Trend consistency check
            if historical_data is not None:
                trend_result = self._check_trend_consistency(predictions, historical_data)
                if trend_result['warnings']:
                    warnings_list.extend(trend_result['warnings'])
                quality_metrics.update(trend_result['metrics'])
            
            # 5. Comfort check
            comfort_result = self._check_comfort_standards(predictions)
            if comfort_result['warnings']:
                warnings_list.extend(comfort_result['warnings'])
            quality_metrics.update(comfort_result['metrics'])
            
            # 6. Seasonal reasonableness check
            seasonal_result = self._check_seasonal_reasonableness(predictions)
            if seasonal_result['warnings']:
                warnings_list.extend(seasonal_result['warnings'])
            quality_metrics.update(seasonal_result['metrics'])
            
            # Calculate comprehensive confidence score
            confidence_score = self._calculate_confidence_score(
                quality_metrics, warnings_list, errors, business_violations
            )
            
            # Determine whether check is passed
            passed = len(errors) == 0 and len(business_violations) == 0
            
            return QualityCheckResult(
                passed=passed,
                confidence_score=confidence_score,
                warnings=warnings_list,
                errors=errors,
                business_rule_violations=business_violations,
                quality_metrics=quality_metrics
            )
            
        except Exception as e:
            self.logger.error(f"Error occurred during prediction quality check: {str(e)}")
            return QualityCheckResult(
                passed=False,
                confidence_score=0.0,
                warnings=[],
                errors=[f"Quality check system error: {str(e)}"],
                business_rule_violations=[],
                quality_metrics={}
            )
    
    def _check_data_completeness(self, predictions: pd.DataFrame) -> Dict:
        """Check data completeness"""
        result = {'passed': True, 'errors': [], 'metrics': {}}
        
        # Check required columns
        required_columns = ['timestamp', 'room_id', 'co2', 'temperature', 'humidity', 'occupancy']
        missing_columns = [col for col in required_columns if col not in predictions.columns]
        
        if missing_columns:
            result['passed'] = False
            result['errors'].append(f"Missing required columns: {missing_columns}")
        
        # Check null values
        null_counts = predictions.isnull().sum()
        total_nulls = null_counts.sum()
        null_percentage = (total_nulls / (len(predictions) * len(predictions.columns))) * 100
        
        result['metrics']['null_percentage'] = null_percentage
        result['metrics']['total_predictions'] = len(predictions)
        
        if null_percentage > 5:  # More than 5% null values
            result['errors'].append(f"Too many null values: {null_percentage:.2f}%")
            result['passed'] = False
        
        # Check data types
        if 'timestamp' in predictions.columns:
            if not pd.api.types.is_datetime64_any_dtype(predictions['timestamp']):
                try:
                    predictions['timestamp'] = pd.to_datetime(predictions['timestamp'])
                except:
                    result['errors'].append("Cannot convert timestamp column to datetime type")
                    result['passed'] = False
        
        return result
    
    def _check_value_ranges(self, predictions: pd.DataFrame) -> Dict:
        """Check whether numeric ranges are reasonable"""
        result = {'passed': True, 'violations': [], 'metrics': {}}
        
        range_checks = {
            'co2': self.business_rules.co2_range,
            'temperature': self.business_rules.temperature_range,
            'humidity': self.business_rules.humidity_range,
            'occupancy': self.business_rules.occupancy_range
        }
        
        for column, (min_val, max_val) in range_checks.items():
            if column in predictions.columns:
                col_data = predictions[column].dropna()
                
                # Calculate the proportion out of range
                out_of_range = ((col_data < min_val) | (col_data > max_val)).sum()
                out_of_range_pct = (out_of_range / len(col_data)) * 100
                
                result['metrics'][f'{column}_out_of_range_pct'] = out_of_range_pct
                result['metrics'][f'{column}_min'] = col_data.min()
                result['metrics'][f'{column}_max'] = col_data.max()
                
                if out_of_range_pct > 1:  # More than 1% of data out of reasonable range
                    result['violations'].append(
                        f"{column} has {out_of_range_pct:.1f}% predictions outside reasonable range "
                        f"[{min_val}, {max_val}], actual range: [{col_data.min():.2f}, {col_data.max():.2f}]"
                    )
                    result['passed'] = False
        
        return result
    
    def _check_change_rates(self, predictions: pd.DataFrame) -> Dict:
        """Check whether change rates are reasonable"""
        result = {'warnings': [], 'metrics': {}}
        
        if 'timestamp' not in predictions.columns:
            return result
        
        # Check grouped by room_id
        change_limits = {
            'co2': self.business_rules.co2_max_hourly_change,
            'temperature': self.business_rules.temperature_max_hourly_change,
            'humidity': self.business_rules.humidity_max_hourly_change,
            'occupancy': self.business_rules.occupancy_max_hourly_change
        }
        
        for room_id in predictions['room_id'].unique():
            room_data = predictions[predictions['room_id'] == room_id].sort_values('timestamp')
            
            for column, max_change in change_limits.items():
                if column in room_data.columns:
                    # Calculate hourly change rate
                    col_data = room_data[column].dropna()
                    if len(col_data) > 1:
                        time_diff = room_data['timestamp'].diff().dt.total_seconds() / 3600  # hours
                        value_diff = col_data.diff().abs()
                        
                        # Avoid division by zero
                        valid_time_diff = time_diff[time_diff > 0]
                        if len(valid_time_diff) > 0:
                            hourly_change = value_diff / time_diff
                            max_hourly_change = hourly_change.max()
                            
                            result['metrics'][f'{column}_max_hourly_change_room_{room_id}'] = max_hourly_change
                            
                            if max_hourly_change > max_change:
                                result['warnings'].append(
                                    f"Room {room_id} {column} change rate too fast: "
                                    f"{max_hourly_change:.2f}/h (limit: {max_change}/h)"
                                )
        
        return result
    
    def _check_trend_consistency(self, predictions: pd.DataFrame, 
                               historical_data: pd.DataFrame) -> Dict:
        """Check trend consistency"""
        result = {'warnings': [], 'metrics': {}}
        
        try:
            # Calculate trend features of historical data
            for column in ['co2', 'temperature', 'humidity', 'occupancy']:
                if column in historical_data.columns and column in predictions.columns:
                    # Calculate statistical features of historical data
                    hist_mean = historical_data[column].mean()
                    hist_std = historical_data[column].std()
                    
                    # Calculate statistical features of prediction data
                    pred_mean = predictions[column].mean()
                    pred_std = predictions[column].std()
                    
                    result['metrics'][f'{column}_hist_mean'] = hist_mean
                    result['metrics'][f'{column}_pred_mean'] = pred_mean
                    result['metrics'][f'{column}_mean_deviation'] = abs(pred_mean - hist_mean) / hist_std
                    
                    # Check mean deviation
                    if abs(pred_mean - hist_mean) > 2 * hist_std:
                        result['warnings'].append(
                            f"{column} predicted mean deviates too much from historical mean: "
                            f"Historical={hist_mean:.2f}, Predicted={pred_mean:.2f}"
                        )
        
        except Exception as e:
            result['warnings'].append(f"Trend consistency check error: {str(e)}")
        
        return result
    
    def _check_comfort_standards(self, predictions: pd.DataFrame) -> Dict:
        """Check comfort standards"""
        result = {'warnings': [], 'metrics': {}}
        
        # Temperature comfort
        if 'temperature' in predictions.columns:
            temp_data = predictions['temperature'].dropna()
            comfort_temp_pct = ((temp_data >= self.business_rules.comfort_temperature_range[0]) & 
                               (temp_data <= self.business_rules.comfort_temperature_range[1])).sum() / len(temp_data) * 100
            result['metrics']['temperature_comfort_percentage'] = comfort_temp_pct
            
            if comfort_temp_pct < 80:  # Less than 80% of time achieves comfort temperature
                result['warnings'].append(f"Low temperature comfort: only {comfort_temp_pct:.1f}% of time in comfort range")
        
        # Humidity comfort
        if 'humidity' in predictions.columns:
            humid_data = predictions['humidity'].dropna()
            comfort_humid_pct = ((humid_data >= self.business_rules.comfort_humidity_range[0]) & 
                                (humid_data <= self.business_rules.comfort_humidity_range[1])).sum() / len(humid_data) * 100
            result['metrics']['humidity_comfort_percentage'] = comfort_humid_pct
            
            if comfort_humid_pct < 70:  # Less than 70% of time achieves comfort humidity
                result['warnings'].append(f"Low humidity comfort: only {comfort_humid_pct:.1f}% of time in comfort range")
        
        # CO2 comfort
        if 'co2' in predictions.columns:
            co2_data = predictions['co2'].dropna()
            comfort_co2_pct = (co2_data <= self.business_rules.comfort_co2_threshold).sum() / len(co2_data) * 100
            result['metrics']['co2_comfort_percentage'] = comfort_co2_pct
            
            if comfort_co2_pct < 70:  # Less than 70% of time CO2 meets threshold
                result['warnings'].append(f"High CO2 levels: only {comfort_co2_pct:.1f}% of time below {self.business_rules.comfort_co2_threshold}ppm")
        
        return result
    
    def _check_seasonal_reasonableness(self, predictions: pd.DataFrame) -> Dict:
        """Check seasonal reasonableness"""
        result = {'warnings': [], 'metrics': {}}
        
        if 'timestamp' not in predictions.columns:
            return result
        
        try:
            # Get prediction time range
            pred_timestamps = pd.to_datetime(predictions['timestamp'])
            current_month = datetime.now().month
            
            # Check temperature reasonableness based on current season
            if 'temperature' in predictions.columns:
                temp_data = predictions['temperature'].dropna()
                temp_mean = temp_data.mean()
                
                # Simple seasonal check (Northern Hemisphere)
                if current_month in [12, 1, 2]:  # Winter
                    if temp_mean > 25:
                        result['warnings'].append(f"Winter predicted temperature too high: average {temp_mean:.1f}°C")
                elif current_month in [6, 7, 8]:  # Summer
                    if temp_mean < 20:
                        result['warnings'].append(f"Summer predicted temperature too low: average {temp_mean:.1f}°C")
                
                result['metrics']['seasonal_temperature_reasonableness'] = temp_mean
        
        except Exception as e:
            result['warnings'].append(f"Seasonal check error: {str(e)}")
        
        return result
    
    def _calculate_confidence_score(self, quality_metrics: Dict, 
                                  warnings: List, errors: List, 
                                  violations: List) -> float:
        """Calculate prediction confidence score (0-100)"""
        base_score = 100.0
        
        # Error penalty
        base_score -= len(errors) * 30
        
        # Business rule violation penalty
        base_score -= len(violations) * 20
        
        # Warning penalty
        base_score -= len(warnings) * 5
        
        # Data quality metrics weighting
        if 'null_percentage' in quality_metrics:
            base_score -= quality_metrics['null_percentage'] * 2
        
        # Range check penalty
        for key, value in quality_metrics.items():
            if 'out_of_range_pct' in key:
                base_score -= value * 3
        
        # Comfort bonus points
        comfort_score = 0
        if 'temperature_comfort_percentage' in quality_metrics:
            comfort_score += quality_metrics['temperature_comfort_percentage'] * 0.1
        if 'humidity_comfort_percentage' in quality_metrics:
            comfort_score += quality_metrics['humidity_comfort_percentage'] * 0.1
        if 'co2_comfort_percentage' in quality_metrics:
            comfort_score += quality_metrics['co2_comfort_percentage'] * 0.1
        
        base_score += comfort_score / 3
        
        return max(0.0, min(100.0, base_score))
    
    def generate_quality_report(self, check_result: QualityCheckResult) -> str:
        """Generate quality check report"""
        report = []
        report.append("="*60)
        report.append("Prediction Quality Check Report")
        report.append("="*60)
        report.append(f"Check time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Check result: {'PASSED' if check_result.passed else 'FAILED'}")
        report.append(f"Confidence score: {check_result.confidence_score:.1f}/100")
        report.append("")
        
        if check_result.errors:
            report.append("FAILED Errors:")
            for error in check_result.errors:
                report.append(f"  - {error}")
            report.append("")
        
        if check_result.business_rule_violations:
            report.append("Business rule violations:")
            for violation in check_result.business_rule_violations:
                report.append(f"  - {violation}")
            report.append("")
        
        if check_result.warnings:
            report.append("WARNING messages:")
            for warning in check_result.warnings:
                report.append(f"  - {warning}")
            report.append("")
        
        if check_result.quality_metrics:
            report.append("Quality metrics:")
            for metric, value in check_result.quality_metrics.items():
                if isinstance(value, float):
                    report.append(f"  - {metric}: {value:.3f}")
                else:
                    report.append(f"  - {metric}: {value}")
            report.append("")
        
        report.append("="*60)
        
        return "\n".join(report)

# Usage example
if __name__ == "__main__":
    # Create quality checker
    quality_checker = PredictionQualityChecker()
    
    # Example data
    sample_predictions = pd.DataFrame({
        'timestamp': pd.date_range('2025-07-19', periods=10, freq='30min'),
        'room_id': [1] * 10,
        'co2': np.random.normal(800, 100, 10),
        'temperature': np.random.normal(23, 2, 10),
        'humidity': np.random.normal(50, 10, 10),
        'occupancy': np.random.normal(2, 0.5, 10)
    })
    
    # Execute quality check
    result = quality_checker.check_prediction_quality(sample_predictions)
    
    # Generate report
    report = quality_checker.generate_quality_report(result)
    print(report)