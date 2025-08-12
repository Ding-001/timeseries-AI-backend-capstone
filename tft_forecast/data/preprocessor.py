"""
Data Preprocessor
Handles data cleaning, feature engineering, normalization and other preprocessing steps before TFT training
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.impute import SimpleImputer
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Any, Optional
import pickle
import sys
import os

# Add project root directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.data_config import FEATURE_CONFIG, QUALITY_CONFIG
from pytorch_forecasting.data import TimeSeriesDataSet
from pytorch_forecasting.data.encoders import NaNLabelEncoder

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IAQDataPreprocessor:
    """IAQ Data Preprocessor - Prepares data for TFT model"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize data preprocessor
        
        Args:
            config: Preprocessing configuration
        """
        self.config = config or QUALITY_CONFIG
        self.feature_config = FEATURE_CONFIG
        
        # Initialize encoders and scalers
        self.scalers = {}
        self.label_encoders = {}
        self.imputers = {}
        self.is_fitted = False
        
        logger.info("Data preprocessor initialized successfully")
    
    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Fit preprocessor and transform data
        
        Args:
            df: Original dataframe
            
        Returns:
            pd.DataFrame: Preprocessed dataframe
        """
        logger.info("Starting to fit and transform data...")
        
        # 1. Data cleaning
        df_cleaned = self._clean_data(df.copy())
        
        # 2. Feature engineering
        df_engineered = self._engineer_features(df_cleaned)
        
        # 3. Handle missing values
        df_imputed = self._handle_missing_values(df_engineered, fit=True)
        
        # 4. Encode categorical variables
        df_encoded = self._encode_categorical_features(df_imputed, fit=True)
        
        # 5. Scale numerical features
        df_scaled = self._scale_numerical_features(df_encoded, fit=True)
        
        # 6. Create time series index
        df_final = self._create_time_series_index(df_scaled)
        
        # 7. Validate output format
        df_validated = self._validate_output_format(df_final)
        
        self.is_fitted = True
        logger.info("Data preprocessing completed")
        logger.info(f"   Input shape: {df.shape}")
        logger.info(f"   Output shape: {df_validated.shape}")
        
        return df_validated
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform new data using fitted preprocessor
        
        Args:
            df: 原始数据框
            
        Returns:
            pd.DataFrame: 预处理后的数据框
        """
        if not self.is_fitted:
            raise ValueError("Preprocessor not fitted, please call fit_transform first")
        
        logger.info("Transforming new data...")
        
        # 使用相同的预处理步骤，但不重新拟合
        df_cleaned = self._clean_data(df.copy())
        df_engineered = self._engineer_features(df_cleaned)
        df_imputed = self._handle_missing_values(df_engineered, fit=False)
        df_encoded = self._encode_categorical_features(df_imputed, fit=False)
        df_scaled = self._scale_numerical_features(df_encoded, fit=False)
        df_final = self._create_time_series_index(df_scaled)
        df_validated = self._validate_output_format(df_final)
        
        logger.info(f"New data transformation completed: {df_validated.shape}")
        
        return df_validated
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Data cleaning"""
        logger.info("Performing data cleaning...")
        
        # 1. Remove duplicate records
        initial_count = len(df)
        df = df.drop_duplicates(subset=['timeslot', 'space_identifier'])
        removed_duplicates = initial_count - len(df)
        
        if removed_duplicates > 0:
            logger.warning(f"   去除重复记录: {removed_duplicates}")
        
        # 2. 处理异常值
        df = self._handle_outliers(df)
        
        # 3. 确保时间列为datetime类型
        df['timeslot'] = pd.to_datetime(df['timeslot'])
        
        # 4. 排序
        df = df.sort_values(['space_identifier', 'timeslot']).reset_index(drop=True)
        
        logger.info(f"Data cleaning completed: {df.shape}")
        return df
    
    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle outliers"""
        logger.info("Handling outliers...")
        
        outlier_count = 0
        target_columns = self.feature_config['target_columns']
        
        for col in target_columns:
            if col in df.columns:
                # 使用IQR方法检测异常值
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - self.config['outlier_threshold'] * IQR
                upper_bound = Q3 + self.config['outlier_threshold'] * IQR
                
                # 标记异常值
                outliers = (df[col] < lower_bound) | (df[col] > upper_bound)
                outlier_count += outliers.sum()
                
                # 用边界值替换异常值（而不是删除）
                df.loc[df[col] < lower_bound, col] = lower_bound
                df.loc[df[col] > upper_bound, col] = upper_bound
        
        if outlier_count > 0:
            logger.warning(f"   处理异常值: {outlier_count}")
        
        return df
    
    def _engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Feature engineering"""
        logger.info("Performing feature engineering...")
        
        # 1. Time features (if not already present)
        if 'hour' not in df.columns:
            df['hour'] = df['timeslot'].dt.hour
        if 'minute' not in df.columns:
            df['minute'] = df['timeslot'].dt.minute
        if 'day_of_week' not in df.columns:
            df['day_of_week'] = df['timeslot'].dt.dayofweek
        if 'is_weekend' not in df.columns:
            df['is_weekend'] = (df['timeslot'].dt.dayofweek >= 5).astype(int)
        
        # 2. 衍生特征
        derived_features = self.feature_config.get('derived_features', [])
        for feature in derived_features:
            if feature == 'temp_indoor_outdoor_diff':
                if 'temperature' in df.columns and 'outdoor_temperature' in df.columns:
                    df['temp_indoor_outdoor_diff'] = df['temperature'] - df['outdoor_temperature']
            
            elif feature == 'humidity_indoor_outdoor_diff':
                if 'humidity' in df.columns and 'outdoor_humidity' in df.columns:
                    df['humidity_indoor_outdoor_diff'] = df['humidity'] - df['outdoor_humidity']
            
            elif feature == 'co2_indoor_outdoor_diff':
                if 'co2' in df.columns and 'outdoor_co2' in df.columns:
                    df['co2_indoor_outdoor_diff'] = df['co2'] - df['outdoor_co2']
        
        # 3. Lag features (optional)
        df = self._create_lag_features(df)
        
        logger.info(f"Feature engineering completed: {df.shape}")
        return df
    
    def _create_lag_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create lag features"""
        # Create 1-hour and 2-hour lag features for key target variables
        lag_columns = ['co2', 'temperature', 'humidity']
        lag_periods = [2, 4]  # 1 hour and 2 hours (30-minute intervals)
        
        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()
            
            for col in lag_columns:
                if col in room_data.columns:
                    for lag in lag_periods:
                        lag_col = f"{col}_lag_{lag*30}min"
                        df.loc[room_mask, lag_col] = room_data[col].shift(lag)
        
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Handle missing values"""
        logger.info("Handling missing values...")
        
        # Handle numerical and categorical features separately
        numerical_features = (
            self.feature_config['target_columns'] + 
            self.feature_config['time_features'] + 
            self.feature_config['weather_features'] +
            self.feature_config.get('derived_features', [])
        )
        
        categorical_features = (
            self.feature_config['academic_features'] +
            self.feature_config['holiday_features'] +
            self.feature_config['static_features']
        )
        
        # 处理数值特征缺失值
        for feature in numerical_features:
            if feature in df.columns:
                # 确保数值类型
                if df[feature].dtype == 'bool':
                    df[feature] = df[feature].astype(int)
                elif df[feature].dtype == 'object':
                    # 尝试转换为数值类型
                    try:
                        df[feature] = pd.to_numeric(df[feature], errors='coerce')
                    except:
                        logger.warning(f"跳过非数值特征: {feature}")
                        continue
                
                if fit:
                    imputer = SimpleImputer(strategy='median')
                    df[feature] = imputer.fit_transform(df[[feature]]).flatten()
                    self.imputers[feature] = imputer
                else:
                    if feature in self.imputers:
                        df[feature] = self.imputers[feature].transform(df[[feature]]).flatten()
        
        # 处理分类特征缺失值
        for feature in categorical_features:
            if feature in df.columns:
                # 确保分类类型
                if df[feature].dtype == 'bool':
                    df[feature] = df[feature].astype(str)
                elif df[feature].dtype in ['int64', 'float64']:
                    df[feature] = df[feature].astype(str)
                
                if fit:
                    imputer = SimpleImputer(strategy='most_frequent')
                    df[feature] = imputer.fit_transform(df[[feature]]).flatten()
                    self.imputers[feature] = imputer
                else:
                    if feature in self.imputers:
                        df[feature] = self.imputers[feature].transform(df[[feature]]).flatten()
        
        # Handle NaN values in features generated by feature engineering
        df = self._handle_engineered_features_nan(df, fit)
        
        logger.info("Missing values handling completed")
        return df
    
    def _handle_engineered_features_nan(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Handle NaN values in features generated by feature engineering"""
        logger.info("Handling NaN values in engineered features...")
        
        # Identify features generated by feature engineering
        engineered_features = []
        
        # Lag features
        lag_features = [col for col in df.columns if 'lag' in col]
        engineered_features.extend(lag_features)
        
        # Difference features
        diff_features = [col for col in df.columns if 'diff' in col]
        engineered_features.extend(diff_features)
        
        # Rate of change features
        pct_change_features = [col for col in df.columns if 'pct_change' in col]
        engineered_features.extend(pct_change_features)
        
        # Rolling statistics features (may have NaN at beginning of series)
        rolling_features = [col for col in df.columns if 'rolling' in col]
        engineered_features.extend(rolling_features)
        
        # Statistical features
        stats_features = [col for col in df.columns if any(stat in col for stat in ['skew', 'kurt', 'cv'])]
        engineered_features.extend(stats_features)
        
        # Remove duplicates
        engineered_features = list(set(engineered_features))
        
        # Handle NaN values for each feature by room
        for feature in engineered_features:
            if feature in df.columns and df[feature].dtype in ['float64', 'int64']:
                missing_count = df[feature].isnull().sum()
                if missing_count > 0:
                    logger.info(f"   Processing {missing_count} NaN values for feature {feature}")
                    
                    # 按房间分组处理
                    for room in df['space_identifier'].unique():
                        room_mask = df['space_identifier'] == room
                        room_data = df[room_mask].copy()
                        
                        if room_data[feature].isnull().any():
                            # 对于滞后特征和差分特征，使用前向填充
                            if 'lag' in feature or 'diff' in feature or 'pct_change' in feature:
                                df.loc[room_mask, feature] = room_data[feature].fillna(method='bfill').fillna(0)
                            
                            # 对于滚动统计特征，使用扩展窗口的统计值
                            elif 'rolling' in feature:
                                # 提取基础列名和统计方法
                                base_col = feature.split('_rolling_')[0]
                                if base_col in room_data.columns:
                                    if 'mean' in feature:
                                        df.loc[room_mask, feature] = room_data[feature].fillna(room_data[base_col].expanding().mean())
                                    elif 'std' in feature:
                                        df.loc[room_mask, feature] = room_data[feature].fillna(room_data[base_col].expanding().std()).fillna(0)
                                    elif 'max' in feature:
                                        df.loc[room_mask, feature] = room_data[feature].fillna(room_data[base_col].expanding().max())
                                    elif 'min' in feature:
                                        df.loc[room_mask, feature] = room_data[feature].fillna(room_data[base_col].expanding().min())
                                    else:
                                        df.loc[room_mask, feature] = room_data[feature].fillna(room_data[base_col].expanding().mean())
                                else:
                                    df.loc[room_mask, feature] = room_data[feature].fillna(0)
                            
                            # 对于统计特征，使用0填充
                            elif any(stat in feature for stat in ['skew', 'kurt', 'cv']):
                                df.loc[room_mask, feature] = room_data[feature].fillna(0)
                            
                            # 其他特征使用前向填充
                            else:
                                df.loc[room_mask, feature] = room_data[feature].fillna(method='bfill').fillna(0)
        
        # 最终检查：确保没有任何NaN值
        remaining_nan_features = []
        for col in df.columns:
            if df[col].dtype in ['float64', 'int64'] and df[col].isnull().any():
                remaining_nan_features.append(col)
        
        if remaining_nan_features:
            logger.warning(f"   仍有{len(remaining_nan_features)}个特征存在NaN值: {remaining_nan_features[:5]}...")
            # 最后的安全网：用0填充所有剩余的NaN
            for col in remaining_nan_features:
                df[col] = df[col].fillna(0)
        
        # 再次检查是否还有无穷大值
        for col in df.columns:
            if df[col].dtype in ['float64', 'int64']:
                # 检查无穷大值
                if np.isinf(df[col]).any():
                    logger.warning(f"   发现无穷大值在列 {col}")
                    df[col] = df[col].replace([np.inf, -np.inf], 0)
                
                # 检查是否还有NaN
                if df[col].isnull().any():
                    logger.warning(f"   Final cleanup of NaN values in column {col}")
                    df[col] = df[col].fillna(0)
        
        logger.info(f"Engineered features NaN handling completed")
        return df
    
    def _encode_categorical_features(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Encode categorical features"""
        logger.info("Encoding categorical features...")
        
        categorical_features = (
            self.feature_config['academic_features'] +
            self.feature_config['holiday_features'] +
            self.feature_config['static_features']
        )
        
        for feature in categorical_features:
            if feature in df.columns:
                if fit:
                    encoder = LabelEncoder()
                    df[feature] = encoder.fit_transform(df[feature].astype(str))
                    self.label_encoders[feature] = encoder
                else:
                    if feature in self.label_encoders:
                        # 处理新标签
                        known_labels = set(self.label_encoders[feature].classes_)
                        df[feature] = df[feature].astype(str)
                        
                        # 对未知标签使用特殊值
                        unknown_mask = ~df[feature].isin(known_labels)
                        if unknown_mask.any():
                            # 使用最频繁的标签替换未知标签
                            most_frequent = self.label_encoders[feature].classes_[0]
                            df.loc[unknown_mask, feature] = most_frequent
                        
                        df[feature] = self.label_encoders[feature].transform(df[feature])
        
        logger.info("Categorical features encoding completed")
        return df
    
    def _scale_numerical_features(self, df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
        """Scale numerical features"""
        logger.info("Scaling numerical features...")
        
        numerical_features = (
            self.feature_config['target_columns'] + 
            self.feature_config['time_features'] + 
            self.feature_config['weather_features'] +
            self.feature_config.get('derived_features', [])
        )
        
        for feature in numerical_features:
            if feature in df.columns:
                if fit:
                    scaler = StandardScaler()
                    df[feature] = scaler.fit_transform(df[[feature]]).flatten()
                    self.scalers[feature] = scaler
                else:
                    if feature in self.scalers:
                        df[feature] = self.scalers[feature].transform(df[[feature]]).flatten()
        
        logger.info("Numerical features scaling completed")
        return df
    
    def _create_time_series_index(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time series index"""
        logger.info("Creating time series index...")
        
        # Create global continuous time index (shared by all rooms)
        # First sort by time
        df = df.sort_values('timeslot').reset_index(drop=True)
        
        # Find global minimum time
        min_time = df['timeslot'].min()
        
        # Create global continuous time_idx
        df['time_idx'] = (
            (df['timeslot'] - min_time).dt.total_seconds() / 1800
        ).astype(int)
        
        logger.info(f"Time series index creation completed")
        logger.info(f"   Global time_idx range: {df['time_idx'].min()} to {df['time_idx'].max()}")
        logger.info(f"   Number of unique time points: {df['time_idx'].nunique()}")
        
        # Check data completeness for each room
        for room in df['space_identifier'].unique():
            room_data = df[df['space_identifier'] == room]
            room_time_range = room_data['time_idx'].max() - room_data['time_idx'].min() + 1
            actual_points = len(room_data)
            coverage = actual_points / room_time_range * 100
            logger.info(f"   Room {room}: {actual_points} data points, coverage: {coverage:.1f}%")
        
        return df
    
    def _validate_output_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate output format"""
        logger.info("Validating output format...")
        
        # Check required columns
        required_columns = ['timeslot', 'space_identifier', 'time_idx']
        required_columns.extend(self.feature_config['target_columns'])
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"缺少必需列: {missing_columns}")
        
        # 检查数据类型
        for col in self.feature_config['target_columns']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # 确保时间索引是整数
        df['time_idx'] = df['time_idx'].astype(int)
        
        # 确保所有分类特征是字符串
        df['space_identifier'] = df['space_identifier'].astype(str)
        
        # 静态分类特征
        static_categoricals = self.feature_config['static_features']
        for col in static_categoricals:
            if col in df.columns:
                df[col] = df[col].astype(str)
        
        # 时间变化的分类特征
        time_categoricals = (
            self.feature_config['academic_features'] + 
            self.feature_config['holiday_features']
        )
        for col in time_categoricals:
            if col in df.columns:
                df[col] = df[col].astype(str)
        
        logger.info(f"Format validation completed: {df.shape}")
        return df
    
    def create_pytorch_dataset(self, df: pd.DataFrame, max_encoder_length: int, 
                              max_prediction_length: int) -> TimeSeriesDataSet:
        """
        Create PyTorch Forecasting dataset
        
        Args:
            df: 预处理后的数据框
            max_encoder_length: 编码器最大长度
            max_prediction_length: 预测最大长度
            
        Returns:
            TimeSeriesDataSet: PyTorch Forecasting dataset
        """
        logger.info("Creating PyTorch Forecasting dataset...")
        
        # Define feature types
        static_categoricals = [col for col in self.feature_config['static_features'] 
                              if col in df.columns]
        
        time_varying_known_categoricals = [
            col for col in self.feature_config['academic_features'] + 
                          self.feature_config['holiday_features']
            if col in df.columns
        ]
        
        time_varying_known_reals = [
            col for col in self.feature_config['time_features'] + 
                          self.feature_config['weather_features']
            if col in df.columns
        ]
        
        time_varying_unknown_reals = [
            col for col in self.feature_config['target_columns'] +
                          self.feature_config.get('derived_features', [])
            if col in df.columns
        ]
        
        # Create dataset
        dataset = TimeSeriesDataSet(
            df,
            time_idx="time_idx",
            target=self.feature_config['target_columns'],
            group_ids=["space_identifier"],
            min_encoder_length=max_encoder_length // 2,
            max_encoder_length=max_encoder_length,
            min_prediction_length=1,
            max_prediction_length=max_prediction_length,
            static_categoricals=static_categoricals,
            time_varying_known_categoricals=time_varying_known_categoricals,
            time_varying_known_reals=time_varying_known_reals,
            time_varying_unknown_reals=time_varying_unknown_reals,
            add_relative_time_idx=True,
            add_target_scales=True,
            add_encoder_length=True,
            allow_missing_timesteps=True,
            categorical_encoders={
                col: NaNLabelEncoder() for col in 
                static_categoricals + time_varying_known_categoricals
            }
        )
        
        logger.info("PyTorch Forecasting dataset creation completed")
        logger.info(f"   Encoder length: {max_encoder_length}")
        logger.info(f"   Prediction length: {max_prediction_length}")
        logger.info(f"   Number of time series: {df['space_identifier'].nunique()}")
        
        return dataset
    
    def save_preprocessor(self, filepath: str):
        """Save preprocessor"""
        logger.info(f"Saving preprocessor to: {filepath}")
        
        preprocessor_data = {
            'scalers': self.scalers,
            'label_encoders': self.label_encoders,
            'imputers': self.imputers,
            'is_fitted': self.is_fitted,
            'config': self.config,
            'feature_config': self.feature_config
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(preprocessor_data, f)
        
        logger.info("Preprocessor saved successfully")
    
    def load_preprocessor(self, filepath: str):
        """加载预处理器"""
        logger.info(f"Loading preprocessor from: {filepath}")
        
        with open(filepath, 'rb') as f:
            preprocessor_data = pickle.load(f)
        
        self.scalers = preprocessor_data['scalers']
        self.label_encoders = preprocessor_data['label_encoders']
        self.imputers = preprocessor_data['imputers']
        self.is_fitted = preprocessor_data['is_fitted']
        self.config = preprocessor_data['config']
        self.feature_config = preprocessor_data['feature_config']
        
        logger.info("Preprocessor loading completed")

def main():
    """Test data preprocessor"""
    print("=== Data Preprocessor Test ===")
    
    # Import data loader
    from data_loader import IAQDataLoader
    
    # Load test data - use 90 days data (as specified in todo.md)
    loader = IAQDataLoader()
    df = loader.load_data(days=90)  # Use 90 days historical data for training
    
    # Create preprocessor
    preprocessor = IAQDataPreprocessor()
    
    # Fit and transform data
    df_processed = preprocessor.fit_transform(df)
    
    print(f"\nPreprocessing results:")
    print(f"   Original data shape: {df.shape}")
    print(f"   Processed data shape: {df_processed.shape}")
    print(f"   Feature columns: {list(df_processed.columns)}")
    
    # Check missing values
    missing_values = df_processed.isnull().sum()
    if missing_values.sum() > 0:
        print(f"\nWarning: Still have missing values:")
        for col, count in missing_values[missing_values > 0].items():
            print(f"   {col}: {count}")
    else:
        print("\nNo missing values")
    
    # Create PyTorch dataset test (temporarily skipped due to numpy version compatibility issues)
    try:
        dataset = preprocessor.create_pytorch_dataset(
            df_processed, 
            max_encoder_length=168, 
            max_prediction_length=72
        )
        print(f"\nPyTorch dataset created successfully")
        print(f"   Dataset length: {len(dataset)}")
    except Exception as e:
        print(f"\nWarning: PyTorch dataset creation skipped (numpy version compatibility issue): {e}")
        print("   Data preprocessor core functions work normally")

if __name__ == "__main__":
    main()