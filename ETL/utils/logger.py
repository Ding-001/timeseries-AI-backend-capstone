"""
Logger configuration and utility functions
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from ..config.settings import settings


def setup_logger(
    name: str = "etl",
    level: str = None,
    log_file: Optional[str] = None,
    console_output: bool = True
) -> logging.Logger:
    """
    Set up logger
    
    Args:
        name: logger name
        level: log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: log file path
        console_output: whether to output to console
    
    Returns:
        Configured logger
    """
    # Create logger
    logger = logging.getLogger(name)
    
    # Set log level
    if level is None:
        level = settings.LOG_LEVEL
    logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        settings.LOG_FORMAT,
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console output
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File output
    if log_file:
        # Ensure log directory exists
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


class ETLLogger:
    """ETL specific logger"""
    
    def __init__(self, job_name: str = "etl_job"):
        self.job_name = job_name
        self.logger = setup_logger(
            name=f"etl.{job_name}",
            log_file=f"logs/{job_name}_{datetime.now().strftime('%Y%m%d')}.log"
        )
    
    def info(self, message: str, **kwargs):
        """Log information"""
        self.logger.info(f"[{self.job_name}] {message}", extra=kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error"""
        self.logger.error(f"[{self.job_name}] {message}", extra=kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning"""
        self.logger.warning(f"[{self.job_name}] {message}", extra=kwargs)
    
    def debug(self, message: str, **kwargs):
        """Log debug"""
        self.logger.debug(f"[{self.job_name}] {message}", extra=kwargs)
    
    def job_start(self, message: str = ""):
        """Log job start"""
        self.info(f"Job started {message}")
    
    def job_end(self, message: str = ""):
        """Log job end"""
        self.info(f"Job completed {message}")
    
    def job_error(self, error: Exception, message: str = ""):
        """Log job error"""
        self.error(f"Job failed: {error} {message}")
    
    def process_batch(self, batch_size: int, processed: int, total: int = None):
        """Log batch processing progress"""
        if total:
            percentage = (processed / total) * 100
            self.info(f"Batch processing progress: {processed}/{total} ({percentage:.1f}%), batch size: {batch_size}")
        else:
            self.info(f"Batch processing progress: {processed} records, batch size: {batch_size}")


# Default logger
logger = setup_logger("etl")