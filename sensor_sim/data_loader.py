import pandas as pd
import logging
from pathlib import Path
from typing import Optional, Iterator, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class DataLoader:
    """
    data loader, support CSV and XLSX format of IAQ data, support multiple worksheets
    """

    def __init__(self, data_path: str, worksheets: Optional[list] = None):
        self.data_path = Path(data_path)
        self.worksheets = worksheets or []
        self.df: Optional[pd.DataFrame] = None
        self._validate_file()

    def _validate_file(self) -> None:
        """validate file path and format"""
        if not self.data_path.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_path}")

        if self.data_path.suffix.lower() not in ['.csv', '.xlsx']:
            raise ValueError(
                f"Unsupported file format: {self.data_path.suffix}")

    def load_data(self) -> pd.DataFrame:
        """load data file, support multiple worksheets"""
        try:
            if self.data_path.suffix.lower() == '.csv':
                # CSV file directly read
                self.df = pd.read_csv(self.data_path)
                logger.info(f"Loaded {len(self.df)} rows from CSV file")
            else:
                # XLSX file, support multiple worksheets
                if self.worksheets:
                    self.df = self._load_multiple_worksheets()
                else:
                    # compatible with old way, read first worksheet
                    self.df = pd.read_excel(self.data_path, engine='openpyxl')
                    logger.info(
                        f"Loaded {len(self.df)} rows from first worksheet")

            # data preprocessing
            self._preprocess_data()

            return self.df

        except Exception as e:
            logger.error(f"Error loading data from {self.data_path}: {e}")
            raise

    def _load_multiple_worksheets(self) -> pd.DataFrame:
        """load multiple worksheets and merge"""
        all_dataframes = []
        total_rows = 0

        logger.info(f"Loading multiple worksheets from {self.data_path}")

        for worksheet_config in self.worksheets:
            if not worksheet_config.get('enabled', True):
                logger.info(
                    f"Skipping disabled worksheet: {worksheet_config['name']}")
                continue

            sheet_name = worksheet_config['name']
            metric_name = worksheet_config['metric']
            value_column = worksheet_config.get(
                'value_column', 'PropertyValue')

            try:
                # read worksheet
                df = pd.read_excel(
                    self.data_path, sheet_name=sheet_name, engine='openpyxl')

                # standardize column names
                if value_column != 'PropertyValue' and value_column in df.columns:
                    df['PropertyValue'] = df[value_column]
                    df = df.drop(columns=[value_column])

                # add metric type
                df['Metric'] = metric_name

                all_dataframes.append(df)
                total_rows += len(df)

                logger.info(
                    f"Loaded {len(df)} rows from worksheet '{sheet_name}' as metric '{metric_name}'")

            except Exception as e:
                logger.error(f"Error loading worksheet '{sheet_name}': {e}")
                # continue processing other worksheets
                continue

        if not all_dataframes:
            raise ValueError("No worksheets were successfully loaded")

        # merge all data
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        logger.info(
            f"Combined {len(all_dataframes)} worksheets, total {total_rows} rows")

        return combined_df

    def _preprocess_data(self) -> None:
        """data preprocessing"""
        if self.df is None:
            return

        # check required columns
        required_columns = ['Timeslot', 'SpaceIdentifier']
        missing_columns = [
            col for col in required_columns if col not in self.df.columns]

        if missing_columns:
            logger.warning(f"Missing columns: {missing_columns}")
            logger.info(f"Available columns: {list(self.df.columns)}")

        # standardize column names
        if 'PropertyValue' in self.df.columns and 'Value' not in self.df.columns:
            self.df['Value'] = self.df['PropertyValue']
            logger.info("Renamed 'PropertyValue' to 'Value'")

        # if no Metric column, set default value
        if 'Metric' not in self.df.columns:
            self.df['Metric'] = 'IAQ'  # default metric name
            logger.info("Added default 'Metric' column with value 'IAQ'")

        # process time column
        if 'Timeslot' in self.df.columns:
            # try to convert to datetime
            try:
                self.df['Timeslot'] = pd.to_datetime(self.df['Timeslot'])
            except Exception as e:
                logger.warning(f"Could not convert Timeslot to datetime: {e}")

        # sort by time
        if 'Timeslot' in self.df.columns:
            self.df = self.df.sort_values('Timeslot').reset_index(drop=True)
            logger.info(f"Data sorted by Timeslot")

        # remove empty rows
        initial_rows = len(self.df)
        self.df = self.df.dropna(subset=['Value'])
        final_rows = len(self.df)

        if initial_rows != final_rows:
            logger.info(
                f"Removed {initial_rows - final_rows} rows with null values")

    def get_data_iterator(self) -> Iterator[Dict[str, Any]]:
        """get data iterator"""
        if self.df is None:
            raise ValueError("Data not loaded. Call load_data() first.")

        for _, row in self.df.iterrows():
            yield row.to_dict()

    def get_data_count(self) -> int:
        """get data row count"""
        return len(self.df) if self.df is not None else 0

    def get_time_range(self) -> tuple:
        """get time range"""
        if self.df is None or 'Timeslot' not in self.df.columns:
            return None, None

        return self.df['Timeslot'].min(), self.df['Timeslot'].max()

    def get_sample_data(self, n: int = 5) -> pd.DataFrame:
        """get sample data"""
        if self.df is None:
            return pd.DataFrame()

        return self.df.head(n)
