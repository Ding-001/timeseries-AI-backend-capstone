"""
data cleaning tool
analyze and clean IAQ data, generate continuous complete data set
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import os
from pathlib import Path

from ..config.settings import settings
from ..utils.logger import ETLLogger


class IAQDataCleaner:
    """
    IAQ data cleaner
    
    features:
    1. analyze data completeness
    2. select continuous time range
    3. filter complete room data
    4. generate cleaned data set
    """
    
    def __init__(self):
        self.logger = ETLLogger("data_cleaner")
        self.raw_data_path = os.path.join(settings.DATA_ROOT_PATH, settings.IAQ_DATA_FILE)
        self.output_path = os.path.join(settings.DATA_ROOT_PATH, "C27_2025_IAQ_data_cleaned.csv")
        
        # metric mapping configuration
        self.metric_mapping = {
            'CO2': 'CO2',
            'Humidity': 'Humidity', 
            'Occupancy': 'Occupancy',
            'Temp1': 'Temperature',  # merge to Temperature
            'Temp2': 'Temperature',  # merge to Temperature
            'Temp3': 'Temperature'   # merge to Temperature
        }
        
    def load_raw_data(self, sample_size: int = None) -> pd.DataFrame:
        """
        load raw data
        
        Args:
            sample_size: sample size, None for all data
            
        Returns:
            raw data DataFrame
        """
        try:
            self.logger.info(f"start loading raw data: {self.raw_data_path}")
            
            if sample_size:
                # sample loading
                df = pd.read_csv(self.raw_data_path, nrows=sample_size)
                self.logger.info(f"sample loading completed, {len(df)} records")
            else:
                # full loading
                df = pd.read_csv(self.raw_data_path)
                self.logger.info(f"full loading completed, {len(df)} records")
            
            return df
            
        except Exception as e:
            self.logger.error(f"data loading failed: {e}")
            raise
    
    def normalize_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        normalize metric names, merge temperature metrics
        
        Args:
            df: raw data DataFrame
            
        Returns:
            normalized data DataFrame
        """
        try:
            self.logger.info("start normalizing metric names")
            
            # create a copy
            df_normalized = df.copy()
            
            # map metric names
            df_normalized['Metric'] = df_normalized['Metric'].map(self.metric_mapping)
            
            # remove unmapped metrics
            df_normalized = df_normalized.dropna(subset=['Metric'])
            
            # for temperature metrics, if there are multiple temperature values at the same time point, take the average
            if 'Temperature' in df_normalized['Metric'].values:
                # group by time point, space, metric, and calculate the average
                df_temp = df_normalized[df_normalized['Metric'] == 'Temperature'].copy()
                
                if len(df_temp) > 0:
                    df_temp_avg = df_temp.groupby([
                        'BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot'
                    ], as_index=False).agg({
                        'Metric': 'first',
                        'Value': 'mean'  # take the average of multiple temperature values
                    })
                    
                    # replace original temperature data
                    df_normalized = df_normalized[df_normalized['Metric'] != 'Temperature']
                    df_normalized = pd.concat([df_normalized, df_temp_avg], ignore_index=True)
            
            # reorder
            df_normalized = df_normalized.sort_values(['SpaceIdentifier', 'Timeslot', 'Metric'])
            df_normalized = df_normalized.reset_index(drop=True)
            
            self.logger.info(f"metric normalization completed, remaining records: {len(df_normalized)}")
            self.logger.info(f"normalized metrics: {df_normalized['Metric'].unique()}")
            
            return df_normalized
            
        except Exception as e:
            self.logger.error(f"metric normalization failed: {e}")
            raise
    
    def analyze_data_quality(self, df: pd.DataFrame) -> Dict:
        """
        analyze data quality
        
        Args:
            df: raw data DataFrame
            
        Returns:
            data quality analysis result
        """
        try:
            self.logger.info("start analyzing data quality")
            
            # convert time column
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # basic statistics
            total_records = len(df)
            time_range = (df['Timeslot'].min(), df['Timeslot'].max())
            
            # count by building
            buildings = df['BuildingIdentifier'].value_counts().to_dict()
            
            # count by metric
            metrics = df['Metric'].value_counts().to_dict()
            
            # count by space
            spaces = df['SpaceIdentifier'].value_counts().to_dict()
            
            # time continuity analysis
            time_intervals = df['Timeslot'].diff().dropna().value_counts().head(10)
            
            # missing value analysis
            missing_values = df.isnull().sum().to_dict()
            
            analysis = {
                'total_records': total_records,
                'time_range': time_range,
                'buildings': buildings,
                'metrics': metrics,
                'spaces_count': len(spaces),
                'top_spaces': dict(list(spaces.items())[:10]),
                'time_intervals': time_intervals.to_dict(),
                'missing_values': missing_values
            }
            
            self.logger.info(f"data quality analysis completed: {analysis}")
            return analysis
            
        except Exception as e:
            self.logger.error(f"data quality analysis failed: {e}")
            raise
    
    def find_continuous_time_range(
        self, 
        df: pd.DataFrame, 
        building: str = "C27",
        min_duration_hours: int = 24,
        required_metrics: List[str] = None
    ) -> Tuple[datetime, datetime]:
        """
        find continuous time range
        
        Args:
            df: data DataFrame
            building: building identifier
            min_duration_hours: minimum duration (hours)
            required_metrics: required metrics list
            
        Returns:
            (start time, end time)
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"find continuous time range: building={building}, minimum duration={min_duration_hours} hours")
            
            # convert time column
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # filter building
            df_building = df[df['BuildingIdentifier'] == building].copy()
            
            # get all time points
            all_times = df_building['Timeslot'].sort_values().unique()
            
            # analyze time interval
            time_diffs = pd.Series(all_times).diff().dropna()
            expected_interval = time_diffs.mode().iloc[0]  # most common time interval
            
            self.logger.info(f"expected time interval: {expected_interval}")
            
            # find continuous time range
            continuous_ranges = []
            start_time = all_times[0]
            
            for i in range(1, len(all_times)):
                current_time = all_times[i]
                prev_time = all_times[i-1]
                
                # if time interval exceeds expected value, there is a gap
                if current_time - prev_time > expected_interval * 1.5:
                    # end current continuous segment
                    if start_time < prev_time:
                        continuous_ranges.append((start_time, prev_time))
                    # start new continuous segment
                    start_time = current_time
            
            # add last continuous segment
            if start_time < all_times[-1]:
                continuous_ranges.append((start_time, all_times[-1]))
            
            # find the longest continuous segment that meets the condition
            best_range = None
            best_duration = timedelta(0)
            
            for start, end in continuous_ranges:
                duration = end - start
                
                if duration >= timedelta(hours=min_duration_hours):
                    # check if the time range contains the required metrics
                    df_range = df_building[
                        (df_building['Timeslot'] >= start) & 
                        (df_building['Timeslot'] <= end)
                    ]
                    
                    available_metrics = set(df_range['Metric'].unique())
                    required_metrics_set = set(required_metrics)
                    
                    if required_metrics_set.issubset(available_metrics):
                        if duration > best_duration:
                            best_duration = duration
                            best_range = (start, end)
            
            if best_range:
                self.logger.info(f"find best continuous time range: {best_range[0]} to {best_range[1]}, duration: {best_duration}")
                return best_range
            else:
                # if no perfect range is found, return the longest range
                if continuous_ranges:
                    longest_range = max(continuous_ranges, key=lambda x: x[1] - x[0])
                    self.logger.warning(f"no perfect range found, return longest range: {longest_range}")
                    return longest_range
                else:
                    raise ValueError("no continuous time range found")
                    
        except Exception as e:
            self.logger.error(f"find continuous time range failed: {e}")
            raise
    
    def find_complete_spaces(
        self, 
        df: pd.DataFrame, 
        time_range: Tuple[datetime, datetime],
        building: str = "C27",
        required_metrics: List[str] = None,
        min_coverage: float = 0.8
    ) -> List[str]:
        """
        find complete spaces
        
        Args:
            df: data DataFrame
            time_range: time range
            building: building identifier
            required_metrics: required metrics list
            min_coverage: minimum data coverage
            
        Returns:
            complete spaces list
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"find complete spaces: building={building}, time range={time_range}")
            
            # convert time column
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # filter data
            df_filtered = df[
                (df['BuildingIdentifier'] == building) &
                (df['Timeslot'] >= time_range[0]) &
                (df['Timeslot'] <= time_range[1])
            ].copy()
            
            # get all time points
            all_times = df_filtered['Timeslot'].sort_values().unique()
            expected_records_per_space = len(all_times) * len(required_metrics)
            
            # group by space and analyze
            space_completeness = {}
            
            for space in df_filtered['SpaceIdentifier'].unique():
                df_space = df_filtered[df_filtered['SpaceIdentifier'] == space]
                
                # check metric completeness
                available_metrics = set(df_space['Metric'].unique())
                required_metrics_set = set(required_metrics)
                
                if not required_metrics_set.issubset(available_metrics):
                    continue
                
                # calculate data coverage for each metric
                metric_coverage = {}
                for metric in required_metrics:
                    df_metric = df_space[df_space['Metric'] == metric]
                    coverage = len(df_metric) / len(all_times)
                    metric_coverage[metric] = coverage
                
                # calculate average coverage
                avg_coverage = np.mean(list(metric_coverage.values()))
                
                space_completeness[space] = {
                    'avg_coverage': avg_coverage,
                    'metric_coverage': metric_coverage,
                    'total_records': len(df_space)
                }
            
            # filter spaces that meet the condition
            complete_spaces = []
            for space, info in space_completeness.items():
                if info['avg_coverage'] >= min_coverage:
                    complete_spaces.append(space)
            
            # Sort by coverage rate
            complete_spaces.sort(
                key=lambda x: space_completeness[x]['avg_coverage'], 
                reverse=True
            )
            
            self.logger.info(f"find {len(complete_spaces)} complete spaces")
            for space in complete_spaces[:10]:  # show top 10 most complete spaces
                coverage = space_completeness[space]['avg_coverage']
                self.logger.info(f"  {space}: coverage {coverage:.2%}")
            
            return complete_spaces
            
        except Exception as e:
            self.logger.error(f"find complete spaces failed: {e}")
            raise
    
    def create_cleaned_dataset(
        self,
        df: pd.DataFrame,
        time_range: Tuple[datetime, datetime],
        spaces: List[str],
        building: str = "C27",
        required_metrics: List[str] = None,
        max_spaces: int = 10
    ) -> pd.DataFrame:
        """
        create cleaned data set
        
        Args:
            df: raw data DataFrame
            time_range: time range
            spaces: space list
            building: building identifier
            required_metrics: required metrics list
            max_spaces: maximum spaces
            
        Returns:
            cleaned data DataFrame
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"create cleaned data set")
            
            # convert time column
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # limit space number
            selected_spaces = spaces[:max_spaces]
            
            # filter data
            df_cleaned = df[
                (df['BuildingIdentifier'] == building) &
                (df['Timeslot'] >= time_range[0]) &
                (df['Timeslot'] <= time_range[1]) &
                (df['SpaceIdentifier'].isin(selected_spaces)) &
                (df['Metric'].isin(required_metrics))
            ].copy()
            
            # data cleaning
            # 1. remove null values
            df_cleaned = df_cleaned.dropna(subset=['Value'])
            
            # 2. convert data type
            df_cleaned['Value'] = pd.to_numeric(df_cleaned['Value'], errors='coerce')
            df_cleaned = df_cleaned.dropna(subset=['Value'])
            
            # 3. handle outliers
            for metric in required_metrics:
                df_metric = df_cleaned[df_cleaned['Metric'] == metric]
                if len(df_metric) > 0:
                    # use IQR method to remove outliers
                    Q1 = df_metric['Value'].quantile(0.25)
                    Q3 = df_metric['Value'].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    
                    # filter outliers
                    df_cleaned = df_cleaned[
                        ~((df_cleaned['Metric'] == metric) & 
                          ((df_cleaned['Value'] < lower_bound) | 
                           (df_cleaned['Value'] > upper_bound)))
                    ]
            
            # 4. sort
            df_cleaned = df_cleaned.sort_values(['SpaceIdentifier', 'Timeslot', 'Metric'])
            
            # 5. reset index
            df_cleaned = df_cleaned.reset_index(drop=True)
            
            self.logger.info(f"cleaned data set created, {len(df_cleaned)} records")
            self.logger.info(f"time range: {time_range[0]} to {time_range[1]}")
            self.logger.info(f"space number: {len(selected_spaces)}")
            self.logger.info(f"metric types: {required_metrics}")
            
            return df_cleaned
            
        except Exception as e:
            self.logger.error(f"create cleaned data set failed: {e}")
            raise
    
    def save_cleaned_data(self, df: pd.DataFrame, output_path: str = None) -> str:
        """
        save cleaned data
        
        Args:
            df: cleaned data DataFrame
            output_path: output path
            
        Returns:
            saved file path
        """
        try:
            if output_path is None:
                output_path = self.output_path
            
            # ensure output directory exists
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            # save data
            df.to_csv(output_path, index=False)
            
            self.logger.info(f"cleaned data saved successfully: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"save cleaned data failed: {e}")
            raise
    
    def run_full_cleaning_pipeline(
        self,
        building: str = "C27",
        min_duration_hours: int = 24,
        required_metrics: List[str] = None,
        max_spaces: int = 10,
        min_coverage: float = 0.8,
        sample_size: int = None
    ) -> str:
        """
        run full cleaning pipeline
        
        Args:
            building: building identifier
            min_duration_hours: minimum duration (hours)
            required_metrics: required metrics list
            max_spaces: maximum spaces
            min_coverage: minimum data coverage
            sample_size: sample size
            
        Returns:
            output file path
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.job_start("start cleaning pipeline")
            
            # 1. load raw data
            df = self.load_raw_data(sample_size=sample_size)
            
            # 2. normalize metric names (merge temperature metrics)
            df = self.normalize_metrics(df)
            
            # 3. analyze data quality
            quality_analysis = self.analyze_data_quality(df)
            
            # 4. find continuous time range
            time_range = self.find_continuous_time_range(
                df, 
                building=building,
                min_duration_hours=min_duration_hours,
                required_metrics=required_metrics
            )
            
            # 5. find complete spaces
            complete_spaces = self.find_complete_spaces(
                df,
                time_range=time_range,
                building=building,
                required_metrics=required_metrics,
                min_coverage=min_coverage
            )
            
            # 6. create cleaned data set
            df_cleaned = self.create_cleaned_dataset(
                df,
                time_range=time_range,
                spaces=complete_spaces,
                building=building,
                required_metrics=required_metrics,
                max_spaces=max_spaces
            )
            
            # 7. save cleaned data
            output_path = self.save_cleaned_data(df_cleaned)
            
            self.logger.job_end(f"cleaning pipeline completed, output file: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.job_error(e, "cleaning pipeline failed")
            raise


def main():
    """main function"""
    cleaner = IAQDataCleaner()
    
    # run cleaning pipeline
    output_path = cleaner.run_full_cleaning_pipeline(
        building="C27",
        min_duration_hours=48,  # at least 48 hours of continuous data
        required_metrics=['CO2', 'Humidity', 'Occupancy', 'Temperature'],
        max_spaces=5,  # maximum 5 spaces
        min_coverage=0.9,  # 90% data coverage
        sample_size=1000000  # sample 1 million records for analysis
    )
    
    print(f"cleaning completed, output file: {output_path}")


if __name__ == "__main__":
    main()