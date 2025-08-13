"""
日志配置和工具函数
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
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径
        console_output: 是否输出到控制台
    
    Returns:
        配置好的日志记录器
    """
    # 创建日志记录器
    logger = logging.getLogger(name)
    
    # 设置日志级别
    if level is None:
        level = settings.LOG_LEVEL
    logger.setLevel(getattr(logging, level.upper()))
    
    # 清除现有的处理器
    logger.handlers.clear()
    
    # 创建格式化器
    formatter = logging.Formatter(
        settings.LOG_FORMAT,
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台输出
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件输出
    if log_file:
        # 确保日志目录存在
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


class ETLLogger:
    """ETL专用日志记录器"""
    
    def __init__(self, job_name: str = "etl_job"):
        self.job_name = job_name
        self.logger = setup_logger(
            name=f"etl.{job_name}",
            log_file=f"logs/{job_name}_{datetime.now().strftime('%Y%m%d')}.log"
        )
    
    def info(self, message: str, **kwargs):
        """记录信息日志"""
        self.logger.info(f"[{self.job_name}] {message}", extra=kwargs)
    
    def error(self, message: str, **kwargs):
        """记录错误日志"""
        self.logger.error(f"[{self.job_name}] {message}", extra=kwargs)
    
    def warning(self, message: str, **kwargs):
        """记录警告日志"""
        self.logger.warning(f"[{self.job_name}] {message}", extra=kwargs)
    
    def debug(self, message: str, **kwargs):
        """记录调试日志"""
        self.logger.debug(f"[{self.job_name}] {message}", extra=kwargs)
    
    def job_start(self, message: str = ""):
        """记录任务开始"""
        self.info(f"任务开始执行 {message}")
    
    def job_end(self, message: str = ""):
        """记录任务结束"""
        self.info(f"任务执行完成 {message}")
    
    def job_error(self, error: Exception, message: str = ""):
        """记录任务错误"""
        self.error(f"任务执行失败: {error} {message}")
    
    def process_batch(self, batch_size: int, processed: int, total: int = None):
        """记录批处理进度"""
        if total:
            percentage = (processed / total) * 100
            self.info(f"批处理进度: {processed}/{total} ({percentage:.1f}%), 批次大小: {batch_size}")
        else:
            self.info(f"批处理进度: {processed} 记录, 批次大小: {batch_size}")


# 默认日志记录器
logger = setup_logger("etl")