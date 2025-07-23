"""
数据清洗工具
分析和清洗IAQ数据，生成连续完整的数据集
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
    IAQ数据清洗器
    
    功能：
    1. 分析数据完整性
    2. 选择连续时间范围
    3. 筛选完整房间数据
    4. 生成清洗后的数据集
    """
    
    def __init__(self):
        self.logger = ETLLogger("data_cleaner")
        self.raw_data_path = os.path.join(settings.DATA_ROOT_PATH, settings.IAQ_DATA_FILE)
        self.output_path = os.path.join(settings.DATA_ROOT_PATH, "C27_2025_IAQ_data_cleaned.csv")
        
        # 指标映射配置
        self.metric_mapping = {
            'CO2': 'CO2',
            'Humidity': 'Humidity', 
            'Occupancy': 'Occupancy',
            'Temp1': 'Temperature',  # 合并到Temperature
            'Temp2': 'Temperature',  # 合并到Temperature
            'Temp3': 'Temperature'   # 合并到Temperature
        }
        
    def load_raw_data(self, sample_size: int = None) -> pd.DataFrame:
        """
        加载原始数据
        
        Args:
            sample_size: 采样大小，None为全部数据
            
        Returns:
            原始数据DataFrame
        """
        try:
            self.logger.info(f"开始加载原始数据: {self.raw_data_path}")
            
            if sample_size:
                # 采样加载
                df = pd.read_csv(self.raw_data_path, nrows=sample_size)
                self.logger.info(f"采样加载完成，共 {len(df)} 条记录")
            else:
                # 全量加载
                df = pd.read_csv(self.raw_data_path)
                self.logger.info(f"全量加载完成，共 {len(df)} 条记录")
            
            return df
            
        except Exception as e:
            self.logger.error(f"数据加载失败: {e}")
            raise
    
    def normalize_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化指标名称，合并温度指标
        
        Args:
            df: 原始数据DataFrame
            
        Returns:
            标准化后的数据DataFrame
        """
        try:
            self.logger.info("开始标准化指标名称")
            
            # 创建副本
            df_normalized = df.copy()
            
            # 映射指标名称
            df_normalized['Metric'] = df_normalized['Metric'].map(self.metric_mapping)
            
            # 移除未映射的指标
            df_normalized = df_normalized.dropna(subset=['Metric'])
            
            # 对于温度指标，如果同一时间点有多个温度值，取平均值
            if 'Temperature' in df_normalized['Metric'].values:
                # 按时间点、空间、指标分组，计算平均值
                df_temp = df_normalized[df_normalized['Metric'] == 'Temperature'].copy()
                
                if len(df_temp) > 0:
                    df_temp_avg = df_temp.groupby([
                        'BuildingIdentifier', 'SpaceIdentifier', 'Level', 'Timeslot'
                    ], as_index=False).agg({
                        'Metric': 'first',
                        'Value': 'mean'  # 多个温度值取平均
                    })
                    
                    # 替换原有温度数据
                    df_normalized = df_normalized[df_normalized['Metric'] != 'Temperature']
                    df_normalized = pd.concat([df_normalized, df_temp_avg], ignore_index=True)
            
            # 重新排序
            df_normalized = df_normalized.sort_values(['SpaceIdentifier', 'Timeslot', 'Metric'])
            df_normalized = df_normalized.reset_index(drop=True)
            
            self.logger.info(f"指标标准化完成，剩余记录: {len(df_normalized)}")
            self.logger.info(f"标准化后的指标: {df_normalized['Metric'].unique()}")
            
            return df_normalized
            
        except Exception as e:
            self.logger.error(f"指标标准化失败: {e}")
            raise
    
    def analyze_data_quality(self, df: pd.DataFrame) -> Dict:
        """
        分析数据质量
        
        Args:
            df: 原始数据DataFrame
            
        Returns:
            数据质量分析结果
        """
        try:
            self.logger.info("开始分析数据质量")
            
            # 转换时间列
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # 基本统计
            total_records = len(df)
            time_range = (df['Timeslot'].min(), df['Timeslot'].max())
            
            # 按建筑物统计
            buildings = df['BuildingIdentifier'].value_counts().to_dict()
            
            # 按指标统计
            metrics = df['Metric'].value_counts().to_dict()
            
            # 按房间统计
            spaces = df['SpaceIdentifier'].value_counts().to_dict()
            
            # 时间连续性分析
            time_intervals = df['Timeslot'].diff().dropna().value_counts().head(10)
            
            # 缺失值分析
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
            
            self.logger.info(f"数据质量分析完成: {analysis}")
            return analysis
            
        except Exception as e:
            self.logger.error(f"数据质量分析失败: {e}")
            raise
    
    def find_continuous_time_range(
        self, 
        df: pd.DataFrame, 
        building: str = "C27",
        min_duration_hours: int = 24,
        required_metrics: List[str] = None
    ) -> Tuple[datetime, datetime]:
        """
        找到连续的时间范围
        
        Args:
            df: 数据DataFrame
            building: 建筑物标识
            min_duration_hours: 最小持续时间（小时）
            required_metrics: 必需的指标列表
            
        Returns:
            (开始时间, 结束时间)
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"寻找连续时间范围: 建筑物={building}, 最小持续时间={min_duration_hours}小时")
            
            # 转换时间列
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # 筛选建筑物
            df_building = df[df['BuildingIdentifier'] == building].copy()
            
            # 获取所有时间点
            all_times = df_building['Timeslot'].sort_values().unique()
            
            # 分析时间间隔
            time_diffs = pd.Series(all_times).diff().dropna()
            expected_interval = time_diffs.mode().iloc[0]  # 最常见的时间间隔
            
            self.logger.info(f"期望时间间隔: {expected_interval}")
            
            # 找到连续时间段
            continuous_ranges = []
            start_time = all_times[0]
            
            for i in range(1, len(all_times)):
                current_time = all_times[i]
                prev_time = all_times[i-1]
                
                # 如果时间间隔超过期望值，说明有断档
                if current_time - prev_time > expected_interval * 1.5:
                    # 结束当前连续段
                    if start_time < prev_time:
                        continuous_ranges.append((start_time, prev_time))
                    # 开始新的连续段
                    start_time = current_time
            
            # 添加最后一个连续段
            if start_time < all_times[-1]:
                continuous_ranges.append((start_time, all_times[-1]))
            
            # 找到满足条件的最长连续段
            best_range = None
            best_duration = timedelta(0)
            
            for start, end in continuous_ranges:
                duration = end - start
                
                if duration >= timedelta(hours=min_duration_hours):
                    # 检查这个时间段内是否有所需的指标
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
                self.logger.info(f"找到最佳连续时间范围: {best_range[0]} 到 {best_range[1]}, 持续时间: {best_duration}")
                return best_range
            else:
                # 如果没有找到完美的范围，返回最长的范围
                if continuous_ranges:
                    longest_range = max(continuous_ranges, key=lambda x: x[1] - x[0])
                    self.logger.warning(f"未找到完美范围，返回最长范围: {longest_range}")
                    return longest_range
                else:
                    raise ValueError("未找到任何连续时间范围")
                    
        except Exception as e:
            self.logger.error(f"寻找连续时间范围失败: {e}")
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
        找到数据完整的房间
        
        Args:
            df: 数据DataFrame
            time_range: 时间范围
            building: 建筑物标识
            required_metrics: 必需的指标列表
            min_coverage: 最小数据覆盖率
            
        Returns:
            完整房间列表
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"寻找完整房间: 建筑物={building}, 时间范围={time_range}")
            
            # 转换时间列
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # 筛选数据
            df_filtered = df[
                (df['BuildingIdentifier'] == building) &
                (df['Timeslot'] >= time_range[0]) &
                (df['Timeslot'] <= time_range[1])
            ].copy()
            
            # 获取所有时间点
            all_times = df_filtered['Timeslot'].sort_values().unique()
            expected_records_per_space = len(all_times) * len(required_metrics)
            
            # 按房间分组分析
            space_completeness = {}
            
            for space in df_filtered['SpaceIdentifier'].unique():
                df_space = df_filtered[df_filtered['SpaceIdentifier'] == space]
                
                # 检查指标完整性
                available_metrics = set(df_space['Metric'].unique())
                required_metrics_set = set(required_metrics)
                
                if not required_metrics_set.issubset(available_metrics):
                    continue
                
                # 计算每个指标的数据覆盖率
                metric_coverage = {}
                for metric in required_metrics:
                    df_metric = df_space[df_space['Metric'] == metric]
                    coverage = len(df_metric) / len(all_times)
                    metric_coverage[metric] = coverage
                
                # 计算平均覆盖率
                avg_coverage = np.mean(list(metric_coverage.values()))
                
                space_completeness[space] = {
                    'avg_coverage': avg_coverage,
                    'metric_coverage': metric_coverage,
                    'total_records': len(df_space)
                }
            
            # 筛选满足条件的房间
            complete_spaces = []
            for space, info in space_completeness.items():
                if info['avg_coverage'] >= min_coverage:
                    complete_spaces.append(space)
            
            # 按覆盖率排序
            complete_spaces.sort(
                key=lambda x: space_completeness[x]['avg_coverage'], 
                reverse=True
            )
            
            self.logger.info(f"找到 {len(complete_spaces)} 个完整房间")
            for space in complete_spaces[:10]:  # 显示前10个最完整的房间
                coverage = space_completeness[space]['avg_coverage']
                self.logger.info(f"  {space}: 覆盖率 {coverage:.2%}")
            
            return complete_spaces
            
        except Exception as e:
            self.logger.error(f"寻找完整房间失败: {e}")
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
        创建清洗后的数据集
        
        Args:
            df: 原始数据DataFrame
            time_range: 时间范围
            spaces: 房间列表
            building: 建筑物标识
            required_metrics: 必需的指标列表
            max_spaces: 最大房间数
            
        Returns:
            清洗后的数据DataFrame
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.info(f"创建清洗后的数据集")
            
            # 转换时间列
            df['Timeslot'] = pd.to_datetime(df['Timeslot'])
            
            # 限制房间数量
            selected_spaces = spaces[:max_spaces]
            
            # 筛选数据
            df_cleaned = df[
                (df['BuildingIdentifier'] == building) &
                (df['Timeslot'] >= time_range[0]) &
                (df['Timeslot'] <= time_range[1]) &
                (df['SpaceIdentifier'].isin(selected_spaces)) &
                (df['Metric'].isin(required_metrics))
            ].copy()
            
            # 数据清洗
            # 1. 去除空值
            df_cleaned = df_cleaned.dropna(subset=['Value'])
            
            # 2. 数据类型转换
            df_cleaned['Value'] = pd.to_numeric(df_cleaned['Value'], errors='coerce')
            df_cleaned = df_cleaned.dropna(subset=['Value'])
            
            # 3. 异常值处理
            for metric in required_metrics:
                df_metric = df_cleaned[df_cleaned['Metric'] == metric]
                if len(df_metric) > 0:
                    # 使用IQR方法去除异常值
                    Q1 = df_metric['Value'].quantile(0.25)
                    Q3 = df_metric['Value'].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    
                    # 过滤异常值
                    df_cleaned = df_cleaned[
                        ~((df_cleaned['Metric'] == metric) & 
                          ((df_cleaned['Value'] < lower_bound) | 
                           (df_cleaned['Value'] > upper_bound)))
                    ]
            
            # 4. 排序
            df_cleaned = df_cleaned.sort_values(['SpaceIdentifier', 'Timeslot', 'Metric'])
            
            # 5. 重置索引
            df_cleaned = df_cleaned.reset_index(drop=True)
            
            self.logger.info(f"清洗后数据集创建完成: {len(df_cleaned)} 条记录")
            self.logger.info(f"时间范围: {time_range[0]} 到 {time_range[1]}")
            self.logger.info(f"房间数量: {len(selected_spaces)}")
            self.logger.info(f"指标类型: {required_metrics}")
            
            return df_cleaned
            
        except Exception as e:
            self.logger.error(f"创建清洗后数据集失败: {e}")
            raise
    
    def save_cleaned_data(self, df: pd.DataFrame, output_path: str = None) -> str:
        """
        保存清洗后的数据
        
        Args:
            df: 清洗后的数据DataFrame
            output_path: 输出路径
            
        Returns:
            保存的文件路径
        """
        try:
            if output_path is None:
                output_path = self.output_path
            
            # 确保输出目录存在
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            # 保存数据
            df.to_csv(output_path, index=False)
            
            self.logger.info(f"清洗后数据保存成功: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"保存清洗后数据失败: {e}")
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
        运行完整的数据清洗流水线
        
        Args:
            building: 建筑物标识
            min_duration_hours: 最小持续时间（小时）
            required_metrics: 必需的指标列表
            max_spaces: 最大房间数
            min_coverage: 最小数据覆盖率
            sample_size: 采样大小
            
        Returns:
            输出文件路径
        """
        try:
            if required_metrics is None:
                required_metrics = ['CO2', 'Humidity', 'Occupancy', 'Temperature']
            
            self.logger.job_start("开始数据清洗流水线")
            
            # 1. 加载原始数据
            df = self.load_raw_data(sample_size=sample_size)
            
            # 2. 标准化指标名称（合并温度指标）
            df = self.normalize_metrics(df)
            
            # 3. 分析数据质量
            quality_analysis = self.analyze_data_quality(df)
            
            # 4. 找到连续时间范围
            time_range = self.find_continuous_time_range(
                df, 
                building=building,
                min_duration_hours=min_duration_hours,
                required_metrics=required_metrics
            )
            
            # 5. 找到完整房间
            complete_spaces = self.find_complete_spaces(
                df,
                time_range=time_range,
                building=building,
                required_metrics=required_metrics,
                min_coverage=min_coverage
            )
            
            # 6. 创建清洗后的数据集
            df_cleaned = self.create_cleaned_dataset(
                df,
                time_range=time_range,
                spaces=complete_spaces,
                building=building,
                required_metrics=required_metrics,
                max_spaces=max_spaces
            )
            
            # 7. 保存清洗后的数据
            output_path = self.save_cleaned_data(df_cleaned)
            
            self.logger.job_end(f"数据清洗流水线完成，输出文件: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.job_error(e, "数据清洗流水线失败")
            raise


def main():
    """主函数 - 运行数据清洗"""
    cleaner = IAQDataCleaner()
    
    # 运行清洗流水线
    output_path = cleaner.run_full_cleaning_pipeline(
        building="C27",
        min_duration_hours=48,  # 至少48小时连续数据
        required_metrics=['CO2', 'Humidity', 'Occupancy', 'Temperature'],
        max_spaces=5,  # 最多5个房间
        min_coverage=0.9,  # 90%数据覆盖率
        sample_size=1000000  # 采样100万条记录进行分析
    )
    
    print(f"数据清洗完成，输出文件: {output_path}")


if __name__ == "__main__":
    main()