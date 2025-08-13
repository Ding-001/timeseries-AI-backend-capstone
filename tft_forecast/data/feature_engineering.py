"""
Feature Engineering Module
Implement advanced feature engineering, including time series features, interaction features, cyclical features, etc.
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

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import FEATURE_CONFIG

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedFeatureEngineer:
    """Advanced Feature Engineer"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize feature engineer
        
        Args:
            config: Feature engineering configuration
        """
        self.config = config or {}
        self.feature_config = FEATURE_CONFIG
        self.scalers = {}
        self.feature_importance = {}
        
        logger.info("Advanced feature engineer initialized successfully")
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Execute complete feature engineering pipeline
        
        Args:
            df: Preprocessed DataFrame
            
        Returns:
            pd.DataFrame: Engineered DataFrame
        """
        logger.info("Starting advanced feature engineering...")
        
        # 1. Time series features
        df = self._create_time_series_features(df)
        
        # 2. Cyclical features
        df = self._create_cyclical_features(df)
        
        # 3. Statistical features
        df = self._create_statistical_features(df)
        
        # 4. Interaction features
        df = self._create_interaction_features(df)
        
        # 5. Trend features
        df = self._create_trend_features(df)
        
        # 6. Anomaly detection features
        df = self._create_anomaly_features(df)
        
        # 7. Business features
        df = self._create_business_features(df)
        
        logger.info(f"Feature engineering completed: {df.shape}")
        return df
    
    def _create_time_series_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time series features"""
        logger.info("Creating time series features...")
        
        # Rolling window features
        windows = [6, 12, 24, 48]  # 3 hours, 6 hours, 12 hours, 24 hours
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')
            
            for col in target_columns:
                if col in room_data.columns:
                    for window in windows:
                        # Rolling mean
                        rolling_mean = room_data[col].rolling(window=window, min_periods=1).mean()
                        df.loc[room_mask, f'{col}_rolling_mean_{window}'] = rolling_mean.fillna(room_data[col])
                        
                        # Rolling standard deviation
                        rolling_std = room_data[col].rolling(window=window, min_periods=1).std()
                        df.loc[room_mask, f'{col}_rolling_std_{window}'] = rolling_std.fillna(0)
                        
                        # Rolling maximum
                        rolling_max = room_data[col].rolling(window=window, min_periods=1).max()
                        df.loc[room_mask, f'{col}_rolling_max_{window}'] = rolling_max.fillna(room_data[col])
                        
                        # Rolling minimum
                        rolling_min = room_data[col].rolling(window=window, min_periods=1).min()
                        df.loc[room_mask, f'{col}_rolling_min_{window}'] = rolling_min.fillna(room_data[col])
        
        return df
    
    def _create_cyclical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create cyclical features"""
        logger.info("Creating cyclical features...")
        
        # Convert time features to cyclical encoding
        if 'hour' in df.columns:
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        
        if 'day_of_week' in df.columns:
            df['day_of_week_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['day_of_week_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
        
        if 'minute' in df.columns:
            df['minute_sin'] = np.sin(2 * np.pi * df['minute'] / 60)
            df['minute_cos'] = np.cos(2 * np.pi * df['minute'] / 60)
        
        # Monthly cyclical (if date information available)
        if 'timeslot' in df.columns:
            df['month'] = df['timeslot'].dt.month
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
            
            # Day of year
            df['day_of_year'] = df['timeslot'].dt.dayofyear
            df['day_of_year_sin'] = np.sin(2 * np.pi * df['day_of_year'] / 365)
            df['day_of_year_cos'] = np.cos(2 * np.pi * df['day_of_year'] / 365)
        
        return df
    
    def _create_statistical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create statistical features"""
        logger.info("Creating statistical features...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()
            
            for col in target_columns:
                if col in room_data.columns:
                    # Quantile features
                    for q in [0.25, 0.5, 0.75]:
                        window_size = 24  # 12 hour window
                        quantile_values = room_data[col].rolling(window=window_size, min_periods=1).quantile(q)
                        df.loc[room_mask, f'{col}_quantile_{int(q*100)}_{window_size}'] = quantile_values.fillna(room_data[col])
                    
                    # Coefficient of variation
                    window_size = 24
                    rolling_mean = room_data[col].rolling(window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(window=window_size, min_periods=1).std()
                    cv_values = rolling_std / (rolling_mean + 1e-8)
                    df.loc[room_mask, f'{col}_cv_{window_size}'] = cv_values.fillna(0)
                    
                    # Skewness and kurtosis
                    window_size = 48  # 24 hour window
                    skew_values = room_data[col].rolling(window=window_size, min_periods=3).skew()
                    df.loc[room_mask, f'{col}_skew_{window_size}'] = skew_values.fillna(0)
                    
                    kurt_values = room_data[col].rolling(window=window_size, min_periods=3).kurt()
                    df.loc[room_mask, f'{col}_kurt_{window_size}'] = kurt_values.fillna(0)
        
        return df
    
    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create interaction features"""
        logger.info("Creating interaction features...")
        
        # Temperature and humidity interaction
        if 'temperature' in df.columns and 'humidity' in df.columns:
            df['temp_humidity_interaction'] = df['temperature'] * df['humidity']
            df['temp_humidity_ratio'] = df['temperature'] / (df['humidity'] + 1e-8)
        
        # CO2 and occupancy interaction
        if 'co2' in df.columns and 'occupancy' in df.columns:
            df['co2_occupancy_interaction'] = df['co2'] * df['occupancy']
            df['co2_per_person'] = df['co2'] / (df['occupancy'] + 1e-8)
        
        # Indoor-outdoor temperature difference and time interaction
        if 'temp_indoor_outdoor_diff' in df.columns and 'hour' in df.columns:
            df['temp_diff_hour_interaction'] = df['temp_indoor_outdoor_diff'] * df['hour']
        
        # Weekend and time interaction
        if 'is_weekend' in df.columns and 'hour' in df.columns:
            df['weekend_hour_interaction'] = df['is_weekend'] * df['hour']
        
        return df
    
    def _create_trend_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create trend features"""
        logger.info("Creating trend features...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')
            
            for col in target_columns:
                if col in room_data.columns:
                    # First order difference
                    diff_1 = room_data[col].diff(1)
                    df.loc[room_mask, f'{col}_diff_1'] = diff_1.fillna(0)
                    
                    # Second order difference
                    diff_2 = room_data[col].diff(2)
                    df.loc[room_mask, f'{col}_diff_2'] = diff_2.fillna(0)
                    
                    # Percentage change
                    pct_change = room_data[col].pct_change()
                    df.loc[room_mask, f'{col}_pct_change'] = pct_change.fillna(0)
                    
                    # Trend direction (up, down, stable)
                    window_size = 6  # 3 hour window
                    rolling_diff = room_data[col].diff(1).rolling(window=window_size).mean()
                    df.loc[room_mask, f'{col}_trend_direction'] = np.sign(rolling_diff).fillna(0)
                    
                    # Trend strength
                    df.loc[room_mask, f'{col}_trend_strength'] = np.abs(rolling_diff).fillna(0)
        
        return df
    
    def _create_anomaly_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create anomaly detection features"""
        logger.info("Creating anomaly detection features...")
        
        target_columns = self.feature_config['target_columns']
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()
            
            for col in target_columns:
                if col in room_data.columns:
                    # Z-score anomaly detection
                    window_size = 48  # 24 hour window
                    rolling_mean = room_data[col].rolling(window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(window=window_size, min_periods=1).std()
                    
                    # Prevent division by zero or extremely small values
                    rolling_std = rolling_std.fillna(0)
                    rolling_std = np.where(rolling_std < 1e-8, 1e-8, rolling_std)
                    
                    z_score = (room_data[col] - rolling_mean) / rolling_std
                    
                    # Ensure z_score has no NaN values
                    z_score = z_score.fillna(0)
                    
                    df.loc[room_mask, f'{col}_z_score'] = z_score
                    df.loc[room_mask, f'{col}_is_anomaly'] = (np.abs(z_score) > 2).astype(int)
                    
                    # Quantile-based anomaly detection
                    q25 = room_data[col].rolling(window=window_size, min_periods=1).quantile(0.25)
                    q75 = room_data[col].rolling(window=window_size, min_periods=1).quantile(0.75)
                    iqr = q75 - q25
                    
                    # Prevent IQR from being zero
                    iqr = iqr.fillna(0)
                    iqr = np.where(iqr < 1e-8, 1e-8, iqr)
                    
                    lower_bound = q25 - 1.5 * iqr
                    upper_bound = q75 + 1.5 * iqr
                    
                    # Ensure bounds have no NaN values
                    lower_bound = lower_bound.fillna(room_data[col].min())
                    upper_bound = upper_bound.fillna(room_data[col].max())
                    
                    df.loc[room_mask, f'{col}_iqr_anomaly'] = (
                        (room_data[col] < lower_bound) | (room_data[col] > upper_bound)
                    ).astype(int)
        
        return df
    
    def _create_business_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create business features"""
        logger.info("Creating business features...")
        
        # Work hours identification
        if 'hour' in df.columns:
            df['is_work_hours'] = ((df['hour'] >= 8) & (df['hour'] <= 18)).astype(int)
            df['is_peak_hours'] = (
                ((df['hour'] >= 8) & (df['hour'] <= 10)) | 
                ((df['hour'] >= 14) & (df['hour'] <= 16))
            ).astype(int)
        
        # Teaching hours identification
        if 'hour' in df.columns and 'is_weekend' in df.columns:
            df['is_teaching_hours'] = (
                (df['is_weekend'] == 0) & 
                (df['hour'] >= 9) & 
                (df['hour'] <= 17)
            ).astype(int)
        
        # Exam period impact
        if 'academic_event' in df.columns:
            df['is_exam_period'] = (df['academic_event'] == 'exam').astype(int)
        
        # Holiday impact
        if 'is_public_holiday' in df.columns:
            df['holiday_effect'] = df['is_public_holiday'].astype(int)
        
        # Seasonal impact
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
        Feature selection
        
        Args:
            df: DataFrame
            target_col: Target column
            method: Selection method ('correlation', 'mutual_info', 'variance')
            
        Returns:
            List[str]: Selected feature list
        """
        logger.info(f"Performing feature selection (method: {method})...")
        
        # Get numeric features
        numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)
        
        if method == 'correlation':
            # Correlation-based feature selection
            correlations = df[numeric_features + [target_col]].corr()[target_col].abs()
            selected_features = correlations.sort_values(ascending=False).head(20).index.tolist()
            if target_col in selected_features:
                selected_features.remove(target_col)
        
        elif method == 'variance':
            # Variance-based feature selection
            variances = df[numeric_features].var()
            selected_features = variances.sort_values(ascending=False).head(20).index.tolist()
        
        else:
            # Default return all numeric features
            selected_features = numeric_features
        
        logger.info(f"Selected {len(selected_features)} features")
        return selected_features
    
    def get_feature_importance(self, df: pd.DataFrame, target_col: str) -> Dict[str, float]:
        """
        Calculate feature importance
        
        Args:
            df: DataFrame
            target_col: Target column
            
        Returns:
            Dict[str, float]: Feature importance dictionary
        """
        logger.info("Calculating feature importance...")
        
        numeric_features = df.select_dtypes(include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)
        
        importance = {}
        
        for feature in numeric_features:
            if feature in df.columns and target_col in df.columns:
                # Calculate correlation
                correlation = df[feature].corr(df[target_col])
                importance[feature] = abs(correlation) if not np.isnan(correlation) else 0.0
        
        # Sort by importance
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
        
        logger.info(f"Calculated importance for {len(importance)} features")
        return importance
    
    def create_feature_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Create feature summary
        
        Args:
            df: DataFrame
            
        Returns:
            Dict[str, Any]: Feature summary
        """
        logger.info("Creating feature summary...")
        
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
    """Test feature engineer"""
    print("=== Advanced Feature Engineer Test ===")
    
    # Import data loader and preprocessor
    from data_loader import IAQDataLoader
    from preprocessor import IAQDataPreprocessor
    
    # Load and preprocess data - use 90 days data (as specified in todo.md)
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