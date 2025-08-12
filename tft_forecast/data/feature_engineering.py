"""
特征工程模块
实现高级特征工程，包括时间序列特征、交互特征、周期性特征等
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime, timedelta
import sys
import os
from scipy import stats
from sklearn.preprocessing import RobustScaler

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import FEATURE_CONFIG

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedFeatureEngineer:
    """高级特征工程器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化特征工程器
        
        Args:
            config: 特征工程配置
        """
        self.config = config or {}
        self.feature_config = FEATURE_CONFIG
        self.scalers = {}
        self.feature_importance = {}
        
        logger.info("Advanced feature engineer initialized successfully")
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        执行完整的特征工程流程
        
        Args:
            df: 预处理后的数据框
            
        Returns:
            pd.DataFrame: 工程化后的数据框
        """
        logger.info("🔧 开始高级特征工程...")
        
        # 1. 时间序列特征
        df = self._create_time_series_features(df)
        
        # 2. 周期性特征
        df = self._create_cyclical_features(df)
        
        # 3. 统计特征
        df = self._create_statistical_features(df)
        
        # 4. 交互特征
        df = self._create_interaction_features(df)
        
        # 5. 趋势特征
        df = self._create_trend_features(df)
        
        # 6. 异常检测特征
        df = self._create_anomaly_features(df)
        
        # 7. 业务特征
        df = self._create_business_features(df)
        
        logger.info(f"Feature engineering completed: {df.shape}")
        return df
    
    def _create_time_series_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建时间序列特征"""
        logger.info("Creating time series features...")
        
        # 滚动窗口特征
        windows = [6, 12, 24, 48]  # 3小时, 6小时, 12小时, 24小时
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')
            
            for col in target_columns:
                if col in room_data.columns:
                    for window in windows:
                        # 滚动均值
                        rolling_mean = room_data[col].rolling(window=window, min_periods=1).mean()
                        df.loc[room_mask, f'{col}_rolling_mean_{window}'] = rolling_mean.fillna(room_data[col])
                        
                        # 滚动标准差
                        rolling_std = room_data[col].rolling(window=window, min_periods=1).std()
                        df.loc[room_mask, f'{col}_rolling_std_{window}'] = rolling_std.fillna(0)
                        
                        # 滚动最大值
                        rolling_max = room_data[col].rolling(window=window, min_periods=1).max()
                        df.loc[room_mask, f'{col}_rolling_max_{window}'] = rolling_max.fillna(room_data[col])
                        
                        # 滚动最小值
                        rolling_min = room_data[col].rolling(window=window, min_periods=1).min()
                        df.loc[room_mask, f'{col}_rolling_min_{window}'] = rolling_min.fillna(room_data[col])
        
        return df
    
    def _create_cyclical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建周期性特征"""
        logger.info("🔄 创建周期性特征...")
        
        # 将时间特征转换为周期性编码
        if 'hour' in df.columns:
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        
        if 'day_of_week' in df.columns:
            df['day_of_week_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['day_of_week_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        if 'minute' in df.columns:
            df['minute_sin'] = np.sin(2 * np.pi * df['minute'] / 60)
            df['minute_cos'] = np.cos(2 * np.pi * df['minute'] / 60)
        
        # 月份周期性（如果有日期信息）
        if 'timeslot' in df.columns:
            df['month'] = df['timeslot'].dt.month
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
            
            # 一年中的天数
            df['day_of_year'] = df['timeslot'].dt.dayofyear
            df['day_of_year_sin'] = np.sin(2 * np.pi * df['day_of_year'] / 365)
            df['day_of_year_cos'] = np.cos(2 * np.pi * df['day_of_year'] / 365)
        
        return df
    
    def _create_statistical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建统计特征"""
        logger.info("Creating statistical features...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()
            
            for col in target_columns:
                if col in room_data.columns:
                    # 分位数特征
                    for q in [0.25, 0.5, 0.75]:
                        window_size = 24  # 12小时窗口
                        quantile_values = room_data[col].rolling(window=window_size, min_periods=1).quantile(q)
                        df.loc[room_mask, f'{col}_quantile_{int(q*100)}_{window_size}'] = quantile_values.fillna(room_data[col])
                    
                    # 变异系数
                    window_size = 24
                    rolling_mean = room_data[col].rolling(window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(window=window_size, min_periods=1).std()
                    cv_values = rolling_std / (rolling_mean + 1e-8)
                    df.loc[room_mask, f'{col}_cv_{window_size}'] = cv_values.fillna(0)
                    
                    # 偏度和峰度
                    window_size = 48  # 24小时窗口
                    skew_values = room_data[col].rolling(window=window_size, min_periods=3).skew()
                    df.loc[room_mask, f'{col}_skew_{window_size}'] = skew_values.fillna(0)
                    
                    kurt_values = room_data[col].rolling(window=window_size, min_periods=3).kurt()
                    df.loc[room_mask, f'{col}_kurt_{window_size}'] = kurt_values.fillna(0)
        
        return df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建交互特征"""
        logger.info("🔗 创建交互特征...")
        
        # 温度和湿度交互
        if 'temperature' in df.columns and 'humidity' in df.columns:
            df['temp_humidity_interaction'] = df['temperature'] * df['humidity']
            df['temp_humidity_ratio'] = df['temperature'] / (df['humidity'] + 1e-8)
        
        # CO2和占用率交互
        if 'co2' in df.columns and 'occupancy' in df.columns:
            df['co2_occupancy_interaction'] = df['co2'] * df['occupancy']
            df['co2_per_person'] = df['co2'] / (df['occupancy'] + 1e-8)
        
        # 室内外温差与时间交互
        if 'temp_indoor_outdoor_diff' in df.columns and 'hour' in df.columns:
            df['temp_diff_hour_interaction'] = df['temp_indoor_outdoor_diff'] * df['hour']
        
        # 是否工作日与时间交互
        if 'is_weekend' in df.columns and 'hour' in df.columns:
            df['weekend_hour_interaction'] = df['is_weekend'] * df['hour']
        
        return df
    
    def _create_trend_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建趋势特征"""
        logger.info("Creating trend features...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')
            
            for col in target_columns:
                if col in room_data.columns:
                    # 一阶差分
                    diff_1 = room_data[col].diff(1)
                    df.loc[room_mask, f'{col}_diff_1'] = diff_1.fillna(0)
                    
                    # 二阶差分
                    diff_2 = room_data[col].diff(2)
                    df.loc[room_mask, f'{col}_diff_2'] = diff_2.fillna(0)
                    
                    # 变化率
                    pct_change = room_data[col].pct_change()
                    df.loc[room_mask, f'{col}_pct_change'] = pct_change.fillna(0)
                    
                    # 趋势方向（上升、下降、平稳）
                    window_size = 6  # 3小时窗口
                    rolling_diff = room_data[col].diff(1).rolling(window=window_size).mean()
                    df.loc[room_mask, f'{col}_trend_direction'] = np.sign(rolling_diff).fillna(0)
                    
                    # 趋势强度
                    df.loc[room_mask, f'{col}_trend_strength'] = np.abs(rolling_diff).fillna(0)
        
        return df
    
    def _create_anomaly_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建异常检测特征"""
        logger.info("🚨 创建异常检测特征...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()
            
            for col in target_columns:
                if col in room_data.columns:
                    # Z-score异常检测
                    window_size = 48  # 24小时窗口
                    rolling_mean = room_data[col].rolling(window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(window=window_size, min_periods=1).std()
                    
                    # 防止除以零或极小值
                    rolling_std = rolling_std.fillna(0)
                    rolling_std = np.where(rolling_std < 1e-8, 1e-8, rolling_std)
                    
                    z_score = (room_data[col] - rolling_mean) / rolling_std
                    
                    # 确保z_score没有NaN值
                    z_score = z_score.fillna(0)
                    
                    df.loc[room_mask, f'{col}_z_score'] = z_score
                    df.loc[room_mask, f'{col}_is_anomaly'] = (np.abs(z_score) > 2).astype(int)
                    
                    # 基于分位数的异常检测
                    q25 = room_data[col].rolling(window=window_size, min_periods=1).quantile(0.25)
                    q75 = room_data[col].rolling(window=window_size, min_periods=1).quantile(0.75)
                    iqr = q75 - q25
                    
                    # 防止IQR为零
                    iqr = iqr.fillna(0)
                    iqr = np.where(iqr < 1e-8, 1e-8, iqr)
                    
                    lower_bound = q25 - 1.5 * iqr
                    upper_bound = q75 + 1.5 * iqr
                    
                    # 确保bounds没有NaN值
                    lower_bound = lower_bound.fillna(room_data[col].min())
                    upper_bound = upper_bound.fillna(room_data[col].max())
                    
                    df.loc[room_mask, f'{col}_iqr_anomaly'] = (
                        (room_data[col] < lower_bound) | (room_data[col] > upper_bound)
                    ).astype(int)
        
        return df
    
    def _create_business_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """创建业务特征"""
        logger.info("🏢 创建业务特征...")
        
        # 工作时间标识
        if 'hour' in df.columns:
            df['is_work_hours'] = ((df['hour'] >= 8) & (df['hour'] <= 18)).astype(int)
            df['is_peak_hours'] = (
                ((df['hour'] >= 8) & (df['hour'] <= 10)) | 
                ((df['hour'] >= 14) & (df['hour'] <= 16))
            ).astype(int)
        
        # 教学时间标识
        if 'hour' in df.columns and 'is_weekend' in df.columns:
            df['is_teaching_hours'] = (
                (df['is_weekend'] == 0) & 
                (df['hour'] >= 9) & 
                (df['hour'] <= 17)
            ).astype(int)
        
        # 考试期间的影响
        if 'academic_event' in df.columns:
            df['is_exam_period'] = (df['academic_event'] == 'exam').astype(int)
        
        # 节假日影响
        if 'is_public_holiday' in df.columns:
            df['holiday_effect'] = df['is_public_holiday'].astype(int)
        
        # 季节性影响
        if 'month' in df.columns:
            df['season'] = df['month'].map({
                12: 'summer', 1: 'summer', 2: 'summer',
                3: 'autumn', 4: 'autumn', 5: 'autumn',
                6: 'winter', 7: 'winter', 8: 'winter',
                9: 'spring', 10: 'spring', 11: 'spring'
            })
        
        return df
    
    def select_features(self, df: pd.DataFrame, target_col: str, 
                       method: str = 'correlation') -> List[str]:
        """
        特征选择
        
        Args:
            df: 数据框
            target_col: 目标列
            method: 选择方法 ('correlation', 'mutual_info', 'variance')
            
        Returns:
            List[str]: 选中的特征列表
        """
        logger.info(f"Performing feature selection (method: {method})...")
        
        # 获取数值特征
        numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)
        
        if method == 'correlation':
            # 基于相关性的特征选择
            correlations = df[numeric_features + [target_col]].corr()[target_col].abs()
            selected_features = correlations.sort_values(ascending=False).head(20).index.tolist()
            if target_col in selected_features:
                selected_features.remove(target_col)
        
        elif method == 'variance':
            # 基于方差的特征选择
            variances = df[numeric_features].var()
            selected_features = variances.sort_values(ascending=False).head(20).index.tolist()
        
        else:
            # 默认返回所有数值特征
            selected_features = numeric_features
        
        logger.info(f"Selected {len(selected_features)} features")
        return selected_features
    
    def get_feature_importance(self, df: pd.DataFrame, target_col: str) -> Dict[str, float]:
        """
        计算特征重要性
        
        Args:
            df: 数据框
            target_col: 目标列
            
        Returns:
            Dict[str, float]: 特征重要性字典
        """
        logger.info("Calculating feature importance...")
        
        numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)
        
        importance = {}
        
        for feature in numeric_features:
            if feature in df.columns and target_col in df.columns:
                # 计算相关性
                correlation = df[feature].corr(df[target_col])
                importance[feature] = abs(correlation) if not np.isnan(correlation) else 0.0
        
        # 按重要性排序
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
        
        logger.info(f"Calculated importance for {len(importance)} features")
        return importance
    
    def create_feature_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        创建特征摘要
        
        Args:
            df: 数据框
            
        Returns:
            Dict[str, Any]: 特征摘要
        """
        logger.info("📋 创建特征摘要...")
        
        summary = {
            'total_features': len(df.columns),
            'numeric_features': len(df.select_dtypes(include=[np.number]).columns),
            'categorical_features': len(df.select_dtypes(include=['object', 'category']).columns),
            'datetime_features': len(df.select_dtypes(include=['datetime']).columns),
            'missing_values': df.isnull().sum().sum(),
            'feature_types': {
                'time_series': len([col for col in df.columns if 'rolling' in col or 'lag' in col]),
                'cyclical': len([col for col in df.columns if 'sin' in col or 'cos' in col]),
                'statistical': len([col for col in df.columns if any(stat in col for stat in ['mean', 'std', 'quantile', 'cv', 'skew', 'kurt'])]),
                'interaction': len([col for col in df.columns if 'interaction' in col or 'ratio' in col]),
                'trend': len([col for col in df.columns if 'diff' in col or 'trend' in col or 'pct_change' in col]),
                'anomaly': len([col for col in df.columns if 'anomaly' in col or 'z_score' in col]),
                'business': len([col for col in df.columns if any(biz in col for biz in ['work', 'teaching', 'exam', 'holiday', 'season'])])
            }
        }
        
        logger.info("Feature summary created successfully")
        return summary

def main():
    """测试特征工程器"""
    print("=== 高级特征工程器测试 ===")
    
    # 导入数据加载器和预处理器
    from data_loader import IAQDataLoader
    from preprocessor import IAQDataPreprocessor
    
    # 加载和预处理数据 - 使用90天数据（按照todo.md规定）
    loader = IAQDataLoader()
    df = loader.load_data(days=90)
    
    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)
    
    # Create feature engineer
    feature_engineer = AdvancedFeatureEngineer()
    
    # Execute feature engineering
    df_engineered = feature_engineer.engineer_features(df_processed)
    
    print(f"\nFeature engineering results:")
    print(f"   Original feature count: {df_processed.shape[1]}")
    print(f"   Engineered feature count: {df_engineered.shape[1]}")
    print(f"   New feature count: {df_engineered.shape[1] - df_processed.shape[1]}")
    
    # Create feature summary
    summary = feature_engineer.create_feature_summary(df_engineered)
    print(f"\nFeature summary:")
    print(f"   Total features: {summary['total_features']}")
    print(f"   Numeric features: {summary['numeric_features']}")
    print(f"   Categorical features: {summary['categorical_features']}")
    print(f"   Missing values: {summary['missing_values']}")
    
    print(f"\nFeature type distribution:")
    for feature_type, count in summary['feature_types'].items():
        print(f"   {feature_type}: {count}")
    
    # Feature importance analysis
    if 'co2' in df_engineered.columns:
        importance = feature_engineer.get_feature_importance(df_engineered, 'co2')
        print(f"\nTop 10 important features for CO2 prediction:")
        for i, (feature, score) in enumerate(list(importance.items())[:10]):
            print(f"   {i+1}. {feature}: {score:.3f}")

if __name__ == "__main__":
    main()