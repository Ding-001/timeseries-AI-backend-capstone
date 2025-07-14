import pandas as pd
import logging
from pathlib import Path
from typing import Optional, Iterator, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class DataLoader:
    """
    数据加载器，支持CSV和XLSX格式的IAQ数据，支持多工作表
    """
    
    def __init__(self, data_path: str, worksheets: Optional[list] = None):
        self.data_path = Path(data_path)
        self.worksheets = worksheets or []
        self.df: Optional[pd.DataFrame] = None
        self._validate_file()
    
    def _validate_file(self) -> None:
        """验证文件路径和格式"""
        if not self.data_path.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_path}")
        
        if self.data_path.suffix.lower() not in ['.csv', '.xlsx']:
            raise ValueError(f"Unsupported file format: {self.data_path.suffix}")
    
    def load_data(self) -> pd.DataFrame:
        """加载数据文件，支持多工作表"""
        try:
            if self.data_path.suffix.lower() == '.csv':
                # CSV文件直接读取
                self.df = pd.read_csv(self.data_path)
                logger.info(f"Loaded {len(self.df)} rows from CSV file")
            else:
                # XLSX文件，支持多工作表
                if self.worksheets:
                    self.df = self._load_multiple_worksheets()
                else:
                    # 兼容旧方式，读取第一个工作表
                    self.df = pd.read_excel(self.data_path, engine='openpyxl')
                    logger.info(f"Loaded {len(self.df)} rows from first worksheet")
            
            # 数据预处理
            self._preprocess_data()
            
            return self.df
            
        except Exception as e:
            logger.error(f"Error loading data from {self.data_path}: {e}")
            raise
    
    def _load_multiple_worksheets(self) -> pd.DataFrame:
        """加载多个工作表并合并"""
        all_dataframes = []
        total_rows = 0
        
        logger.info(f"Loading multiple worksheets from {self.data_path}")
        
        for worksheet_config in self.worksheets:
            if not worksheet_config.get('enabled', True):
                logger.info(f"Skipping disabled worksheet: {worksheet_config['name']}")
                continue
            
            sheet_name = worksheet_config['name']
            metric_name = worksheet_config['metric']
            value_column = worksheet_config.get('value_column', 'PropertyValue')
            
            try:
                # 读取工作表
                df = pd.read_excel(self.data_path, sheet_name=sheet_name, engine='openpyxl')
                
                # 标准化列名
                if value_column != 'PropertyValue' and value_column in df.columns:
                    df['PropertyValue'] = df[value_column]
                    df = df.drop(columns=[value_column])
                
                # 添加指标类型
                df['Metric'] = metric_name
                
                all_dataframes.append(df)
                total_rows += len(df)
                
                logger.info(f"Loaded {len(df)} rows from worksheet '{sheet_name}' as metric '{metric_name}'")
                
            except Exception as e:
                logger.error(f"Error loading worksheet '{sheet_name}': {e}")
                # 继续处理其他工作表
                continue
        
        if not all_dataframes:
            raise ValueError("No worksheets were successfully loaded")
        
        # 合并所有数据
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        logger.info(f"Combined {len(all_dataframes)} worksheets, total {total_rows} rows")
        
        return combined_df
    
    def _preprocess_data(self) -> None:
        """数据预处理"""
        if self.df is None:
            return
        
        # 检查必要的列
        required_columns = ['Timeslot', 'SpaceIdentifier']
        missing_columns = [col for col in required_columns if col not in self.df.columns]
        
        if missing_columns:
            logger.warning(f"Missing columns: {missing_columns}")
            logger.info(f"Available columns: {list(self.df.columns)}")
            
        # 标准化列名
        if 'PropertyValue' in self.df.columns and 'Value' not in self.df.columns:
            self.df['Value'] = self.df['PropertyValue']
            logger.info("Renamed 'PropertyValue' to 'Value'")
            
        # 如果没有Metric列，设置默认值（兼容旧方式）
        if 'Metric' not in self.df.columns:
            self.df['Metric'] = 'IAQ'  # 默认指标名称
            logger.info("Added default 'Metric' column with value 'IAQ'")
        
        # 处理时间列
        if 'Timeslot' in self.df.columns:
            # 尝试转换为datetime
            try:
                self.df['Timeslot'] = pd.to_datetime(self.df['Timeslot'])
            except Exception as e:
                logger.warning(f"Could not convert Timeslot to datetime: {e}")
        
        # 按时间排序
        if 'Timeslot' in self.df.columns:
            self.df = self.df.sort_values('Timeslot').reset_index(drop=True)
            logger.info(f"Data sorted by Timeslot")
        
        # 移除空值行
        initial_rows = len(self.df)
        self.df = self.df.dropna(subset=['Value'])
        final_rows = len(self.df)
        
        if initial_rows != final_rows:
            logger.info(f"Removed {initial_rows - final_rows} rows with null values")
    
    def get_data_iterator(self) -> Iterator[Dict[str, Any]]:
        """获取数据迭代器"""
        if self.df is None:
            raise ValueError("Data not loaded. Call load_data() first.")
        
        for _, row in self.df.iterrows():
            yield row.to_dict()
    
    def get_data_count(self) -> int:
        """获取数据行数"""
        return len(self.df) if self.df is not None else 0
    
    def get_time_range(self) -> tuple:
        """获取时间范围"""
        if self.df is None or 'Timeslot' not in self.df.columns:
            return None, None
        
        return self.df['Timeslot'].min(), self.df['Timeslot'].max()
    
    def get_sample_data(self, n: int = 5) -> pd.DataFrame:
        """获取样本数据"""
        if self.df is None:
            return pd.DataFrame()
        
        return self.df.head(n)