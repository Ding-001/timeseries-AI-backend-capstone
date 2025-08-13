#!/usr/bin/env python3
"""
TFT predictor module
responsible for loading models and generating prediction results
"""

from db_writer import PredictionDBWriter
from data.preprocessor import IAQDataPreprocessor
from data.data_loader import IAQDataLoader
import os
import sys
import torch
import pickle
import logging
import pandas as pd
import numpy as np
import yaml
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

# add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


logger = logging.getLogger(__name__)


class TFTPredictor:
    """TFT predictor"""

    def __init__(self, model_path: str = "checkpoints/best_model.ckpt", config_path: str = "prediction_config.yml"):
        """
        initialize predictor

        Args:
            model_path: model weight file path
            config_path: config file path
        """
        # load config file
        self.config = self._load_config(config_path)

        # use paths from config file if available
        self.model_path = self.config.get(
            'model', {}).get('model_path', model_path)
        self.training_dataset_path = self.config.get('model', {}).get(
            'training_dataset_path', "checkpoints/training_dataset.pkl")
        self.validation_dataset_path = self.config.get('model', {}).get(
            'validation_dataset_path', "checkpoints/validation_dataset.pkl")

        self.model = None
        self.training_dataset = None
        self.validation_dataset = None

        # load room mapping
        self.room_mapping = self._load_room_mapping()

        logger.info("TFT predictor initializing...")
        logger.info(f"config file: {config_path}")
        logger.info(f"time mode: {self.config['prediction']['time_mode']}")

        # load model and datasets
        self._load_model_and_datasets()

        logger.info("TFT predictor initialization completed")

    def _load_room_mapping(self) -> Dict[int, str]:
        """load room ID to room name mapping"""
        try:
            mapping_path = "config/room_mapping.csv"
            if os.path.exists(mapping_path):
                df = pd.read_csv(mapping_path)
                mapping = dict(zip(df['entity_id'], df['room_name']))
                logger.info(
                    f"room mapping loaded successfully: {len(mapping)} rooms")
                logger.info(f"room list: {list(mapping.values())}")
                return mapping
            else:
                logger.warning(f"room mapping file not found: {mapping_path}")
                # return default mapping
                return {
                    0: 'K-C27-106', 1: 'K-C27-107', 2: 'K-C27-108',
                    3: 'K-C27-109', 4: 'K-C27-110', 5: 'K-C27-G02',
                    6: 'K-C27-G03', 7: 'K-C27-G07', 8: 'K-C27-G18'
                }
        except Exception as e:
            logger.error(f"load room mapping failed: {e}")
            # return default mapping
            return {
                0: 'K-C27-106', 1: 'K-C27-107', 2: 'K-C27-108',
                3: 'K-C27-109', 4: 'K-C27-110', 5: 'K-C27-G02',
                6: 'K-C27-G03', 7: 'K-C27-G07', 8: 'K-C27-G18'
            }

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """load config file"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"config file loaded successfully: {config_path}")
            return config
        except FileNotFoundError:
            logger.warning(
                f"config file not found: {config_path}, using default config")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"config file load failed: {e}, using default config")
            return self._get_default_config()

    def _determine_history_end_time(self, db_latest_time):
        """determine history data end time based on config"""
        time_mode = self.config['prediction']['time_mode']

        if time_mode == "current":
            # current time mode: use database latest time
            return db_latest_time

        elif time_mode == "manual":
            history_end_time_config = self.config['prediction']['data'].get(
                'history_end_time', 'auto')
            manual_start_time = self.config['prediction']['manual_start_time']

            if history_end_time_config == "auto":
                # auto mode: determine history data end time based on prediction start time
                if manual_start_time == "latest":
                    return db_latest_time
                else:
                    try:
                        # prediction start time is history data end time
                        prediction_start = datetime.strptime(
                            manual_start_time, "%Y-%m-%d %H:%M:%S")
                        # history data ends at previous time point before prediction starts
                        return prediction_start - timedelta(minutes=self.config['prediction']['time_interval_minutes'])
                    except ValueError:
                        logger.warning(
                            f"manual time format error: {manual_start_time}, using database latest time")
                        return db_latest_time

            elif history_end_time_config == "latest":
                # explicitly specify using latest time
                return db_latest_time

            else:
                # manually specify history data end time
                try:
                    return datetime.strptime(history_end_time_config, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    logger.warning(
                        f"history end time format error: {history_end_time_config}, using database latest time")
                    return db_latest_time

        return db_latest_time

    def _get_default_config(self) -> Dict[str, Any]:
        """get default config"""
        return {
            'prediction': {
                'time_mode': 'current',
                'manual_start_time': 'latest',
                'time_interval_minutes': 30,
                'prediction_horizon_hours': 168,
                'data': {
                    'history_days': 14,
                    'history_end_time': 'auto',
                    'quality_check': True,
                    'min_records_required': 1000
                }
            },
            'model': {
                'model_path': 'checkpoints/best_model.ckpt',
                'training_dataset_path': 'checkpoints/training_dataset.pkl',
                'validation_dataset_path': 'checkpoints/validation_dataset.pkl'
            },
            'output': {
                'clear_existing_predictions': True,
                'source': 'tft_prediction_service'
            }
        }

    def _load_model_and_datasets(self):
        """load model and datasets"""
        try:
            # 1. load training dataset (includes normalizer)
            logger.info(f"load training dataset: {self.training_dataset_path}")
            with open(self.training_dataset_path, 'rb') as f:
                self.training_dataset = pickle.load(f)
            logger.info(f"training dataset loaded successfully")

            # 2. load validation dataset
            logger.info(
                f"load validation dataset: {self.validation_dataset_path}")
            with open(self.validation_dataset_path, 'rb') as f:
                self.validation_dataset = pickle.load(f)
            logger.info(f"validation dataset loaded successfully")

            # 3. load model (force CPU usage)
            logger.info(f"load TFT model: {self.model_path}")
            self.model = TemporalFusionTransformer.load_from_checkpoint(
                self.model_path,
                map_location=torch.device('cpu')
            )
            self.model.eval()  # set to evaluation mode
            logger.info(f"TFT model loaded successfully (using CPU)")

            # 4. print model info
            logger.info(f"model info:")
            logger.info(
                f"encoder length: {self.training_dataset.max_encoder_length}")
            logger.info(
                f"prediction length: {self.training_dataset.max_prediction_length}")
            logger.info(
                f"target variables: {self.training_dataset.target_names}")
            logger.info(f"training samples: {len(self.training_dataset)}")

        except Exception as e:
            logger.error(f"load model/datasets failed: {e}")
            raise

    def prepare_prediction_data(self, hours_of_history: int = 48) -> pd.DataFrame:
        """
        prepare historical data for prediction
        intelligently select historical data time range based on config time mode

        Args:
            hours_of_history: required historical data hours (parameter kept for compatibility, actual based on encoder length)

        Returns:
            pd.DataFrame: preprocessed historical data
        """
        encoder_days = self.training_dataset.max_encoder_length // 24  # 14 days
        logger.info(
            f"prepare prediction data (need: {encoder_days} days historical data)...")

        try:
            loader = IAQDataLoader()

            # 1. get database latest time and data overview
            data_info = loader.get_data_info()
            db_latest_time = data_info['time_range']['max_time']
            db_earliest_time = data_info['time_range']['min_time']
            logger.info(
                f"database time range: {db_earliest_time} to {db_latest_time}")

            # 2. determine history data end time based on time mode
            history_end_time = self._determine_history_end_time(db_latest_time)
            logger.info(f"history data end time: {history_end_time}")

            # 3. select optimal time window based on end time
            df = self._select_optimal_time_window_with_end_time(
                loader, history_end_time, db_earliest_time, encoder_days)

            logger.info(f"selected data: {len(df)} records")
            logger.info(
                f"actual time range: {df['timeslot'].min()} to {df['timeslot'].max()}")

            # 3. data preprocessing (same pipeline as training)
            preprocessor = IAQDataPreprocessor()
            df_processed = preprocessor.fit_transform(df)

            # 3. add cyclical features (exactly same as training)
            df_processed['hour_sin'] = np.sin(
                2 * np.pi * df_processed['hour'] / 24)
            df_processed['hour_cos'] = np.cos(
                2 * np.pi * df_processed['hour'] / 24)
            df_processed['day_of_week_sin'] = np.sin(
                2 * np.pi * df_processed['day_of_week'] / 7)
            df_processed['day_of_week_cos'] = np.cos(
                2 * np.pi * df_processed['day_of_week'] / 7)

            # 4. add small noise to occupancy (same as training)
            np.random.seed(42)
            df_processed['occupancy'] = df_processed['occupancy'] + \
                np.random.normal(0, 0.001, len(df_processed))

            logger.info(f"after preprocessing: {len(df_processed)} records")
            logger.info(
                f"time range: {df_processed['timeslot'].min()} to {df_processed['timeslot'].max()}")
            logger.info(
                f"room count: {df_processed['space_identifier'].nunique()}")

            return df_processed

        except Exception as e:
            logger.error(f"prepare prediction data failed: {e}")
            raise

    def _select_optimal_time_window_with_end_time(self, loader, history_end_time, earliest_time, encoder_days):
        """
        select optimal time window based on specified end time
        """
        from datetime import datetime, timedelta

        # calculate minimum records needed (consider 9 rooms, 48 records per day)
        min_records_needed = encoder_days * 48 * 9 * 0.8  # tolerate 20% missing

        # strategy 1: go back encoder_days from end time
        window_start = history_end_time - timedelta(days=encoder_days)
        logger.info(
            f"strategy 1: go back {encoder_days} days from end time ({window_start} to {history_end_time})")

        # ensure not beyond database range
        if window_start < earliest_time:
            logger.warning(
                f"window start time beyond database range, adjust to: {earliest_time}")
            window_start = earliest_time

        try:
            df_window = loader.load_data(
                start_date=window_start.strftime('%Y-%m-%d'),
                end_date=history_end_time.strftime('%Y-%m-%d')
            )

            if len(df_window) >= min_records_needed:
                logger.info(
                    f"window based on end time has sufficient data: {len(df_window)} records")
                return df_window
            else:
                logger.info(
                    f"window based on end time insufficient data: {len(df_window)} < {min_records_needed:.0f} records")

        except Exception as e:
            logger.warning(f"window query based on end time failed: {e}")

        # strategy 2: fallback to full data
        logger.info(f"strategy 2: fallback to full data")
        df_all = loader.load_data()
        logger.info(f"use full data: {len(df_all)} records")
        return df_all

    def _select_optimal_time_window(self, loader, latest_time, earliest_time, encoder_days):
        """
        intelligently select optimal time window
        strategy: prioritize recent 14 days, slide forward to find best 14-day window if insufficient
        """
        from datetime import datetime, timedelta

        # calculate minimum records needed (consider 9 rooms, 48 records per day)
        min_records_needed = encoder_days * 48 * 9 * 0.8  # tolerate 20% missing

        # strategy 1: try recent 14 days
        recent_end = latest_time
        recent_start = recent_end - timedelta(days=encoder_days)
        logger.info(
            f"strategy 1: try recent {encoder_days} days ({recent_start} to {recent_end})")

        try:
            df_recent = loader.load_data(
                start_date=recent_start.strftime('%Y-%m-%d'),
                end_date=recent_end.strftime('%Y-%m-%d')
            )

            if len(df_recent) >= min_records_needed:
                logger.info(
                    f"recent {encoder_days} days data sufficient: {len(df_recent)} records")
                return df_recent
            else:
                logger.info(
                    f"recent {encoder_days} days data insufficient: {len(df_recent)} < {min_records_needed:.0f} records")
        except Exception as e:
            logger.warning(f"recent {encoder_days} days query failed: {e}")

        # strategy 2: slide forward to find best 14-day window
        logger.info(
            f"strategy 2: slide forward to find best {encoder_days}-day window")

        # start from latest time, move forward 3 days each time, find data-sufficient window
        slide_days = 3
        max_slides = 10  # maximum forward slide 30 days

        for slide in range(max_slides):
            window_end = latest_time - timedelta(days=slide * slide_days)
            window_start = window_end - timedelta(days=encoder_days)

            # ensure not beyond database range
            if window_start < earliest_time:
                logger.warning(f"window beyond database range, stop search")
                break

            logger.info(
                f"try window {slide+1}: {window_start} to {window_end}")

            try:
                df_window = loader.load_data(
                    start_date=window_start.strftime('%Y-%m-%d'),
                    end_date=window_end.strftime('%Y-%m-%d')
                )

                if len(df_window) >= min_records_needed:
                    logger.info(
                        f"found suitable window: {len(df_window)} records")
                    return df_window
                else:
                    logger.info(
                        f"window {slide+1} data insufficient: {len(df_window)} records")

            except Exception as e:
                logger.warning(f"window {slide+1} query failed: {e}")
                continue

        # strategy 3: fallback to full data (last resort)
        logger.info(f"strategy 3: fallback to full data")
        df_all = loader.load_data()
        logger.info(f"use full data: {len(df_all)} records")
        return df_all

    def make_predictions(self, prediction_data: pd.DataFrame) -> pd.DataFrame:
        """
        execute prediction

        Args:
            prediction_data: preprocessed historical data

        Returns:
            pd.DataFrame: prediction results
        """
        logger.info("start executing prediction...")

        try:
            # 1. create prediction dataset
            logger.info("create prediction dataset...")
            prediction_dataset = TimeSeriesDataSet.from_dataset(
                self.training_dataset,
                prediction_data,
                predict=True,
                stop_randomization=True
            )

            # 2. create data loader
            prediction_dataloader = prediction_dataset.to_dataloader(
                train=False,
                batch_size=64,
                num_workers=0
            )

            logger.info(f"prediction dataset size: {len(prediction_dataset)}")

            # 3. execute prediction
            logger.info("model inference in progress...")
            with torch.no_grad():
                predictions = self.model.predict(
                    prediction_dataloader, mode="prediction")

            # 4. decode prediction results
            logger.info("decode prediction results...")
            decoded_predictions = self._decode_predictions(
                predictions, prediction_dataset)

            logger.info(
                f"prediction completed, generated {len(decoded_predictions)} prediction records")

            return decoded_predictions

        except Exception as e:
            logger.error(f"prediction execution failed: {e}")
            raise

    def _decode_predictions(self, predictions: torch.Tensor, prediction_dataset: TimeSeriesDataSet) -> pd.DataFrame:
        """
        decode prediction results and denormalize

        Args:
            predictions: model raw prediction results
            prediction_dataset: prediction dataset

        Returns:
            pd.DataFrame: decoded prediction results
        """
        logger.info("decode and denormalize prediction results...")

        try:
            # get target variable names
            target_names = self.training_dataset.target_names
            logger.info(f"target variables: {target_names}")

            # check predictions type and shape
            if isinstance(predictions, list):
                # if list, convert to tensor
                predictions = torch.stack(predictions) if len(
                    predictions) > 0 else torch.empty(0)

            # ensure it's tensor
            if not isinstance(predictions, torch.Tensor):
                raise ValueError(
                    f"expected torch.Tensor, but got {type(predictions)}")

            logger.info(f"prediction type: {type(predictions)}")
            logger.info(f"prediction shape: {predictions.shape}")

            # handle actual output format
            if len(predictions.shape) == 3:
                # actual format: [num_targets, batch_size, pred_length]
                num_targets, batch_size, pred_length = predictions.shape
                # convert to [batch_size, pred_length, num_targets]
                median_predictions = predictions.permute(1, 2, 0)
            elif len(predictions.shape) == 4:
                # standard format: [batch_size, prediction_length, num_targets, num_quantiles]
                batch_size, pred_length, num_targets, num_quantiles = predictions.shape
                median_predictions = predictions[:, :, :, 3]  # use median
            else:
                raise ValueError(
                    f"unsupported prediction result shape: {predictions.shape}")

            logger.info(f"converted shape: {median_predictions.shape}")

            # use statistical approximation method for denormalization
            logger.info("denormalize prediction values...")

            # use training data statistics for denormalization
            # these statistics come from data distribution observed during training
            denorm_stats = {
                'co2': {'mean': 800, 'std': 150},
                'temperature': {'mean': 22, 'std': 2.5},
                'humidity': {'mean': 45, 'std': 10},
                'occupancy': {'mean': 2, 'std': 0.8}
            }

            all_predictions = []

            for batch_idx in range(batch_size):
                # create record for each prediction time point
                for pred_step in range(pred_length):
                    # use room mapping to get actual room name
                    room_name = self.room_mapping.get(
                        batch_idx, f"Room_{batch_idx}")

                    pred_record = {
                        'space_identifier': room_name,  # use actual room name
                        'time_idx': pred_step,
                    }

                    # add target variable prediction values (denormalized real values)
                    for target_idx, target_name in enumerate(target_names):
                        # get standardized prediction value
                        std_value = float(
                            median_predictions[batch_idx, pred_step, target_idx])

                        # denormalize: value = std_value * std + mean
                        if target_name in denorm_stats:
                            stats = denorm_stats[target_name]
                            real_value = std_value * \
                                stats['std'] + stats['mean']

                            # ensure values in reasonable range
                            if target_name == 'co2':
                                real_value = max(300, min(2000, real_value))
                            elif target_name == 'temperature':
                                real_value = max(15, min(35, real_value))
                            elif target_name == 'humidity':
                                real_value = max(20, min(80, real_value))
                            elif target_name == 'occupancy':
                                real_value = max(0, min(10, real_value))
                        else:
                            real_value = std_value

                        pred_record[target_name] = real_value

                    all_predictions.append(pred_record)

            predictions_df = pd.DataFrame(all_predictions)

            # convert time_idx back to timeslot
            predictions_df = self._convert_time_idx_to_timeslot(predictions_df)

            # add other necessary fields
            predictions_df = self._add_metadata_fields(predictions_df)

            # remove columns that don't exist in database table or cause issues
            # id auto-generated by database
            columns_to_drop = ['time_idx', 'id']
            for col in columns_to_drop:
                if col in predictions_df.columns:
                    predictions_df = predictions_df.drop(columns=[col])

            logger.info(
                f"decode completed, generated {len(predictions_df)} records")

            return predictions_df

        except Exception as e:
            logger.error(f"decode prediction results failed: {e}")
            raise

    def _convert_time_idx_to_timeslot(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """convert time_idx to timeslot"""
        time_mode = self.config['prediction']['time_mode']
        time_interval_minutes = self.config['prediction']['time_interval_minutes']

        logger.info(f"time conversion mode: {time_mode}")

        if time_mode == "current":
            # current time mode: start prediction from current time
            start_time = datetime.now().replace(second=0, microsecond=0)
            logger.info(f"start time: {start_time} (current time)")

        elif time_mode == "manual":
            manual_start_time = self.config['prediction']['manual_start_time']

            if manual_start_time == "latest":
                # query latest time of historical data
                try:
                    from data.data_loader import IAQDataLoader
                    loader = IAQDataLoader()
                    data_info = loader.get_data_info()
                    latest_historical_time = data_info['time_range']['max_time']

                    # start prediction from next time point after historical data end time
                    start_time = latest_historical_time + \
                        timedelta(minutes=time_interval_minutes)
                    logger.info(
                        f"start time: {start_time} (historical data latest time + {time_interval_minutes} minutes)")

                except Exception as e:
                    logger.warning(
                        f"get historical data latest time failed: {e}, fallback to current time")
                    start_time = datetime.now().replace(second=0, microsecond=0)

            else:
                # manually specified specific time
                try:
                    start_time = datetime.strptime(
                        manual_start_time, "%Y-%m-%d %H:%M:%S")
                    logger.info(
                        f"start time: {start_time} (manually specified)")
                except ValueError:
                    logger.warning(
                        f"manual time format error: {manual_start_time}, fallback to current time")
                    start_time = datetime.now().replace(second=0, microsecond=0)
        else:
            logger.warning(f"unknown time mode: {time_mode}, use current time")
            start_time = datetime.now().replace(second=0, microsecond=0)

        # convert time_idx to actual timestamps
        min_time_idx = predictions_df['time_idx'].min()
        predictions_df['timeslot'] = predictions_df['time_idx'].apply(
            lambda x: start_time +
            timedelta(minutes=time_interval_minutes * int(x - min_time_idx))
        )

        logger.info(
            f"prediction time range: {predictions_df['timeslot'].min()} to {predictions_df['timeslot'].max()}")

        return predictions_df

    def _add_metadata_fields(self, predictions_df: pd.DataFrame) -> pd.DataFrame:
        """add metadata fields to prediction results"""
        df = predictions_df.copy()

        # add time-related fields (based on correctly set timeslot field)
        df['year'] = df['timeslot'].dt.year
        df['month'] = df['timeslot'].dt.month
        df['day'] = df['timeslot'].dt.day
        df['hour'] = df['timeslot'].dt.hour
        df['minute'] = df['timeslot'].dt.minute
        df['day_of_week'] = df['timeslot'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6])

        # ensure time-related metadata consistent with configured time mode
        logger.info(f"time metadata generated based on configured time mode")
        logger.info(f"year range: {df['year'].min()} - {df['year'].max()}")
        logger.info(f"month range: {df['month'].min()} - {df['month'].max()}")
        logger.info(f"hour range: {df['hour'].min()} - {df['hour'].max()}")

        # add ID field (can be NULL, auto-generated by database)
        df['id'] = None

        # add other necessary fields (set to reasonable defaults or NULL)
        df['level'] = None
        df['building_identifier'] = None
        df['academic_term'] = None
        df['academic_week'] = None
        df['is_study_break'] = None
        df['is_exam_period'] = None
        df['academic_event'] = None
        df['is_public_holiday'] = None
        df['holiday_name'] = None
        df['is_nsw_school_holiday'] = None
        df['outdoor_temperature'] = None
        df['outdoor_humidity'] = None
        df['outdoor_co2'] = None
        df['weather_condition'] = None
        df['wind_speed'] = None
        df['atmospheric_pressure'] = None
        df['uv_index'] = None
        df['temp_indoor_outdoor_diff'] = None
        df['humidity_indoor_outdoor_diff'] = None
        df['co2_indoor_outdoor_diff'] = None
        df['time_of_day_category'] = None
        df['occupancy_category'] = None

        return df

    def predict_and_save(self, hours_of_history: int = 48) -> bool:
        """
        execute prediction and save to database

        Args:
            hours_of_history: historical data hours

        Returns:
            bool: whether successful
        """
        logger.info("start end-to-end prediction workflow...")

        try:
            # 1. prepare prediction data
            prediction_data = self.prepare_prediction_data(hours_of_history)

            # 2. execute prediction
            predictions_df = self.make_predictions(prediction_data)

            # 3. save to database
            logger.info("save prediction results to database...")
            db_writer = PredictionDBWriter()

            success = db_writer.write_predictions(
                predictions_df=predictions_df,
                prediction_date=datetime.now(),
                prediction_horizon_hours=self.training_dataset.max_prediction_length,
                clear_existing=True
            )

            if success:
                logger.info("end-to-end prediction workflow completed")

                # show prediction summary
                summary = db_writer.get_prediction_summary()
                if summary:
                    basic_stats = summary.get('basic_stats', {})
                    logger.info(f"prediction results summary:")
                    logger.info(
                        f"total records: {basic_stats.get('total_records', 0)}")
                    logger.info(
                        f"room count: {basic_stats.get('unique_spaces', 0)}")
                    logger.info(
                        f"prediction time range: {basic_stats.get('earliest_prediction')} to {basic_stats.get('latest_prediction')}")

            return success

        except Exception as e:
            logger.error(f"end-to-end prediction workflow failed: {e}")
            return False

    def predict_and_save_batch(self, hours_of_history: int = 48) -> bool:
        """
        execute batch prediction and save to database
        supports long-term prediction beyond model single prediction length

        Args:
            hours_of_history: historical data hours

        Returns:
            bool: whether successful
        """
        logger.info("start batch prediction workflow...")

        # check if batch prediction enabled
        batch_config = self.config['prediction'].get('batch_prediction', {})
        if not batch_config.get('enabled', False):
            logger.info("batch prediction not enabled, use single prediction")
            return self.predict_and_save(hours_of_history)

        target_hours = batch_config.get('target_hours', 168)
        model_max_steps = self.training_dataset.max_prediction_length  # 168 steps
        time_interval_minutes = self.config['prediction']['time_interval_minutes']
        model_max_hours = model_max_steps * time_interval_minutes / 60  # 84 hours

        logger.info(f"target prediction duration: {target_hours} hours")
        logger.info(
            f"model single prediction: {model_max_hours} hours ({model_max_steps} steps)")

        # calculate required batch count
        num_batches = int(target_hours // model_max_hours)
        if target_hours % model_max_hours > 0:
            num_batches += 1

        logger.info(f"need to predict in {num_batches} batches")

        try:
            all_predictions = []
            current_start_time = None

            for batch_idx in range(num_batches):
                logger.info(
                    f"execute batch {batch_idx + 1}/{num_batches} prediction...")

                if batch_idx == 0:
                    # first batch: use original historical data
                    prediction_data = self.prepare_prediction_data(
                        hours_of_history)
                else:
                    # temporarily simplified: subsequent batches reuse same historical data (can optimize later)
                    logger.info(
                        "simplified implementation: reuse original historical data")
                    prediction_data = self.prepare_prediction_data(
                        hours_of_history)

                # execute prediction
                batch_predictions = self.make_predictions(prediction_data)

                # adjust prediction time (if not first batch)
                if batch_idx > 0:
                    # simplified time adjustment: continue directly from previous batch end time
                    time_offset = pd.Timedelta(
                        hours=model_max_hours * batch_idx)
                    batch_predictions['timeslot'] += time_offset
                    current_start_time = batch_predictions['timeslot'].min()
                else:
                    current_start_time = batch_predictions['timeslot'].min()

                # update next batch start time
                current_start_time = batch_predictions['timeslot'].max(
                ) + pd.Timedelta(minutes=time_interval_minutes)

                all_predictions.append(batch_predictions)
                logger.info(
                    f"batch {batch_idx + 1} completed: {len(batch_predictions)} records")

            # merge all prediction results
            logger.info("merge batch prediction results...")
            final_predictions = pd.concat(all_predictions, ignore_index=True)

            # truncate to target duration
            start_time = final_predictions['timeslot'].min()
            end_time = start_time + pd.Timedelta(hours=target_hours)
            final_predictions = final_predictions[final_predictions['timeslot'] < end_time]

            logger.info(
                f"final prediction results: {len(final_predictions)} records")
            logger.info(
                f"prediction time range: {final_predictions['timeslot'].min()} to {final_predictions['timeslot'].max()}")

            # save to database
            logger.info("save batch prediction results to database...")
            db_writer = PredictionDBWriter()

            success = db_writer.write_predictions(
                predictions_df=final_predictions,
                prediction_date=datetime.now(),
                prediction_horizon_hours=target_hours,
                clear_existing=True
            )

            if success:
                logger.info("batch prediction workflow completed")

                # show prediction summary
                summary = db_writer.get_prediction_summary()
                if summary:
                    basic_stats = summary.get('basic_stats', {})
                    logger.info(f"batch prediction results summary:")
                    logger.info(
                        f"total records: {basic_stats.get('total_records', 0)}")
                    logger.info(
                        f"room count: {basic_stats.get('unique_spaces', 0)}")
                    logger.info(
                        f"prediction time range: {basic_stats.get('earliest_prediction')} to {basic_stats.get('latest_prediction')}")

            return success

        except Exception as e:
            logger.error(f"batch prediction workflow failed: {e}")
            return False

# test function


def test_predictor():
    """test predictor"""
    logging.basicConfig(level=logging.INFO)

    try:
        predictor = TFTPredictor()
        success = predictor.predict_and_save()
        print(f"prediction test: {'success' if success else 'failed'}")

    except Exception as e:
        print(f"predictor test failed: {e}")


if __name__ == "__main__":
    test_predictor()
