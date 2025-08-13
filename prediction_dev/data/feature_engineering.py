"""
feature engineering module
implements advanced feature engineering including time series, interaction, cyclical features
"""

from config.data_config import FEATURE_CONFIG
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
from datetime import datetime, timedelta
import sys
import os
from scipy import stats
from sklearn.preprocessing import RobustScaler

# add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# set logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AdvancedFeatureEngineer:
    """advanced feature engineer"""

    def __init__(self, config: Dict[str, Any] = None):
        """
        initialize feature engineer

        Args:
            config: feature engineering configuration
        """
        self.config = config or {}
        self.feature_config = FEATURE_CONFIG
        self.scalers = {}
        self.feature_importance = {}

        logger.info("advanced feature engineer initialized")

    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        execute complete feature engineering pipeline

        Args:
            df: preprocessed dataframe

        Returns:
            pd.DataFrame: engineered dataframe
        """
        logger.info("start advanced feature engineering...")

        # 1. time series features
        df = self._create_time_series_features(df)

        # 2. cyclical features
        df = self._create_cyclical_features(df)

        # 3. statistical features
        df = self._create_statistical_features(df)

        # 4. interaction features
        df = self._create_interaction_features(df)

        # 5. trend features
        df = self._create_trend_features(df)

        # 6. anomaly detection features
        df = self._create_anomaly_features(df)

        # 7. business features
        df = self._create_business_features(df)

        logger.info(f"feature engineering completed: {df.shape}")
        return df

    def _create_time_series_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create time series features"""
        logger.info("create time series features...")

        # rolling window features
        windows = [6, 12, 24, 48]  # 3h, 6h, 12h, 24h
        target_columns = self.feature_config['target_columns']

        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')

            for col in target_columns:
                if col in room_data.columns:
                    for window in windows:
                        # rolling mean
                        rolling_mean = room_data[col].rolling(
                            window=window, min_periods=1).mean()
                        df.loc[room_mask, f'{col}_rolling_mean_{window}'] = rolling_mean.fillna(
                            room_data[col])

                        # rolling std
                        rolling_std = room_data[col].rolling(
                            window=window, min_periods=1).std()
                        df.loc[room_mask, f'{col}_rolling_std_{window}'] = rolling_std.fillna(
                            0)

                        # rolling max
                        rolling_max = room_data[col].rolling(
                            window=window, min_periods=1).max()
                        df.loc[room_mask, f'{col}_rolling_max_{window}'] = rolling_max.fillna(
                            room_data[col])

                        # rolling min
                        rolling_min = room_data[col].rolling(
                            window=window, min_periods=1).min()
                        df.loc[room_mask, f'{col}_rolling_min_{window}'] = rolling_min.fillna(
                            room_data[col])

        return df

    def _create_cyclical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create cyclical features"""
        logger.info("create cyclical features...")

        # convert time features to cyclical encoding
        if 'hour' in df.columns:
            df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
            df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)

        if 'day_of_week' in df.columns:
            df['day_of_week_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['day_of_week_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)

        if 'minute' in df.columns:
            df['minute_sin'] = np.sin(2 * np.pi * df['minute'] / 60)
            df['minute_cos'] = np.cos(2 * np.pi * df['minute'] / 60)

        # monthly cyclical (if date info available)
        if 'timeslot' in df.columns:
            df['month'] = df['timeslot'].dt.month
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)

            # day of year
            df['day_of_year'] = df['timeslot'].dt.dayofyear
            df['day_of_year_sin'] = np.sin(2 * np.pi * df['day_of_year'] / 365)
            df['day_of_year_cos'] = np.cos(2 * np.pi * df['day_of_year'] / 365)

        return df

    def _create_statistical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create statistical features"""
        logger.info("create statistical features...")

        target_columns = self.feature_config['target_columns']

        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()

            for col in target_columns:
                if col in room_data.columns:
                    # quantile features
                    for q in [0.25, 0.5, 0.75]:
                        window_size = 24  # 12h window
                        quantile_values = room_data[col].rolling(
                            window=window_size, min_periods=1).quantile(q)
                        df.loc[room_mask, f'{col}_quantile_{int(q*100)}_{window_size}'] = quantile_values.fillna(
                            room_data[col])

                    # coefficient of variation
                    window_size = 24
                    rolling_mean = room_data[col].rolling(
                        window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(
                        window=window_size, min_periods=1).std()
                    cv_values = rolling_std / (rolling_mean + 1e-8)
                    df.loc[room_mask,
                           f'{col}_cv_{window_size}'] = cv_values.fillna(0)

                    # skewness and kurtosis
                    window_size = 48  # 24h window
                    skew_values = room_data[col].rolling(
                        window=window_size, min_periods=3).skew()
                    df.loc[room_mask,
                           f'{col}_skew_{window_size}'] = skew_values.fillna(0)

                    kurt_values = room_data[col].rolling(
                        window=window_size, min_periods=3).kurt()
                    df.loc[room_mask,
                           f'{col}_kurt_{window_size}'] = kurt_values.fillna(0)

        return df

    def _create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create interaction features"""
        logger.info("create interaction features...")

        # temperature and humidity interaction
        if 'temperature' in df.columns and 'humidity' in df.columns:
            df['temp_humidity_interaction'] = df['temperature'] * df['humidity']
            df['temp_humidity_ratio'] = df['temperature'] / \
                (df['humidity'] + 1e-8)

        # CO2 and occupancy interaction
        if 'co2' in df.columns and 'occupancy' in df.columns:
            df['co2_occupancy_interaction'] = df['co2'] * df['occupancy']
            df['co2_per_person'] = df['co2'] / (df['occupancy'] + 1e-8)

        # indoor-outdoor temp diff and time interaction
        if 'temp_indoor_outdoor_diff' in df.columns and 'hour' in df.columns:
            df['temp_diff_hour_interaction'] = df['temp_indoor_outdoor_diff'] * df['hour']

        # weekend and time interaction
        if 'is_weekend' in df.columns and 'hour' in df.columns:
            df['weekend_hour_interaction'] = df['is_weekend'] * df['hour']

        return df

    def _create_trend_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create trend features"""
        logger.info("create trend features...")

        target_columns = self.feature_config['target_columns']

        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy().sort_values('timeslot')

            for col in target_columns:
                if col in room_data.columns:
                    # first order difference
                    diff_1 = room_data[col].diff(1)
                    df.loc[room_mask, f'{col}_diff_1'] = diff_1.fillna(0)

                    # second order difference
                    diff_2 = room_data[col].diff(2)
                    df.loc[room_mask, f'{col}_diff_2'] = diff_2.fillna(0)

                    # percentage change
                    pct_change = room_data[col].pct_change()
                    df.loc[room_mask,
                           f'{col}_pct_change'] = pct_change.fillna(0)

                    # trend direction (up, down, stable)
                    window_size = 6  # 3h window
                    rolling_diff = room_data[col].diff(
                        1).rolling(window=window_size).mean()
                    df.loc[room_mask, f'{col}_trend_direction'] = np.sign(
                        rolling_diff).fillna(0)

                    # trend strength
                    df.loc[room_mask, f'{col}_trend_strength'] = np.abs(
                        rolling_diff).fillna(0)

        return df

    def _create_anomaly_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create anomaly detection features"""
        logger.info("create anomaly detection features...")

        target_columns = self.feature_config['target_columns']

        for room in df['space_identifier'].unique():
            room_mask = df['space_identifier'] == room
            room_data = df[room_mask].copy()

            for col in target_columns:
                if col in room_data.columns:
                    # Z-score anomaly detection
                    window_size = 48  # 24h window
                    rolling_mean = room_data[col].rolling(
                        window=window_size, min_periods=1).mean()
                    rolling_std = room_data[col].rolling(
                        window=window_size, min_periods=1).std()

                    # prevent division by zero or very small values
                    rolling_std = rolling_std.fillna(0)
                    rolling_std = np.where(
                        rolling_std < 1e-8, 1e-8, rolling_std)

                    z_score = (room_data[col] - rolling_mean) / rolling_std

                    # ensure z_score has no NaN values
                    z_score = z_score.fillna(0)

                    df.loc[room_mask, f'{col}_z_score'] = z_score
                    df.loc[room_mask, f'{col}_is_anomaly'] = (
                        np.abs(z_score) > 2).astype(int)

                    # quantile-based anomaly detection
                    q25 = room_data[col].rolling(
                        window=window_size, min_periods=1).quantile(0.25)
                    q75 = room_data[col].rolling(
                        window=window_size, min_periods=1).quantile(0.75)
                    iqr = q75 - q25

                    # prevent IQR from being zero
                    iqr = iqr.fillna(0)
                    iqr = np.where(iqr < 1e-8, 1e-8, iqr)

                    lower_bound = q25 - 1.5 * iqr
                    upper_bound = q75 + 1.5 * iqr

                    # ensure bounds have no NaN values
                    lower_bound = lower_bound.fillna(room_data[col].min())
                    upper_bound = upper_bound.fillna(room_data[col].max())

                    df.loc[room_mask, f'{col}_iqr_anomaly'] = (
                        (room_data[col] < lower_bound) | (
                            room_data[col] > upper_bound)
                    ).astype(int)

        return df

    def _create_business_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """create business features"""
        logger.info("create business features...")

        # work hours indicator
        if 'hour' in df.columns:
            df['is_work_hours'] = ((df['hour'] >= 8) & (
                df['hour'] <= 18)).astype(int)
            df['is_peak_hours'] = (
                ((df['hour'] >= 8) & (df['hour'] <= 10)) |
                ((df['hour'] >= 14) & (df['hour'] <= 16))
            ).astype(int)

        # teaching hours indicator
        if 'hour' in df.columns and 'is_weekend' in df.columns:
            df['is_teaching_hours'] = (
                (df['is_weekend'] == 0) &
                (df['hour'] >= 9) &
                (df['hour'] <= 17)
            ).astype(int)

        # exam period impact
        if 'academic_event' in df.columns:
            df['is_exam_period'] = (df['academic_event'] == 'exam').astype(int)

        # holiday impact
        if 'is_public_holiday' in df.columns:
            df['holiday_effect'] = df['is_public_holiday'].astype(int)

        # seasonal impact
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
        feature selection

        Args:
            df: dataframe
            target_col: target column
            method: selection method ('correlation', 'mutual_info', 'variance')

        Returns:
            List[str]: selected feature list
        """
        logger.info(f"execute feature selection (method: {method})...")

        # get numeric features
        numeric_features = df.select_dtypes(
            include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)

        if method == 'correlation':
            # correlation-based feature selection
            correlations = df[numeric_features +
                              [target_col]].corr()[target_col].abs()
            selected_features = correlations.sort_values(
                ascending=False).head(20).index.tolist()
            if target_col in selected_features:
                selected_features.remove(target_col)

        elif method == 'variance':
            # variance-based feature selection
            variances = df[numeric_features].var()
            selected_features = variances.sort_values(
                ascending=False).head(20).index.tolist()

        else:
            # default return all numeric features
            selected_features = numeric_features

        logger.info(f"selected {len(selected_features)} features")
        return selected_features

    def get_feature_importance(self, df: pd.DataFrame, target_col: str) -> Dict[str, float]:
        """
        calculate feature importance

        Args:
            df: dataframe
            target_col: target column

        Returns:
            Dict[str, float]: feature importance dictionary
        """
        logger.info("calculate feature importance...")

        numeric_features = df.select_dtypes(
            include=[np.number]).columns.tolist()
        if target_col in numeric_features:
            numeric_features.remove(target_col)

        importance = {}

        for feature in numeric_features:
            if feature in df.columns and target_col in df.columns:
                # calculate correlation
                correlation = df[feature].corr(df[target_col])
                importance[feature] = abs(
                    correlation) if not np.isnan(correlation) else 0.0

        # sort by importance
        importance = dict(
            sorted(importance.items(), key=lambda x: x[1], reverse=True))

        logger.info(f"calculated importance for {len(importance)} features")
        return importance

    def create_feature_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        create feature summary

        Args:
            df: dataframe

        Returns:
            Dict[str, Any]: feature summary
        """
        logger.info("create feature summary...")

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

        logger.info("feature summary created")
        return summary


def main():
    """test feature engineer"""
    print("=== advanced feature engineer test ===")

    # import data loader and preprocessor
    from data_loader import IAQDataLoader
    from preprocessor import IAQDataPreprocessor

    # load and preprocess data - use 90 days data (as per todo.md)
    loader = IAQDataLoader()
    df = loader.load_data(days=90)

    preprocessor = IAQDataPreprocessor()
    df_processed = preprocessor.fit_transform(df)

    # create feature engineer
    feature_engineer = AdvancedFeatureEngineer()

    # execute feature engineering
    df_engineered = feature_engineer.engineer_features(df_processed)

    print(f"\nfeature engineering results:")
    print(f"   original features: {df_processed.shape[1]}")
    print(f"   engineered features: {df_engineered.shape[1]}")
    print(f"   new features: {df_engineered.shape[1] - df_processed.shape[1]}")

    # create feature summary
    summary = feature_engineer.create_feature_summary(df_engineered)
    print(f"\nfeature summary:")
    print(f"   total features: {summary['total_features']}")
    print(f"   numeric features: {summary['numeric_features']}")
    print(f"   categorical features: {summary['categorical_features']}")
    print(f"   missing values: {summary['missing_values']}")

    print(f"\nfeature type distribution:")
    for feature_type, count in summary['feature_types'].items():
        print(f"   {feature_type}: {count}")

    # feature importance analysis
    if 'co2' in df_engineered.columns:
        importance = feature_engineer.get_feature_importance(
            df_engineered, 'co2')
        print(f"\ntop 10 important features for CO2 prediction:")
        for i, (feature, score) in enumerate(list(importance.items())[:10]):
            print(f"   {i+1}. {feature}: {score:.3f}")


if __name__ == "__main__":
    main()
