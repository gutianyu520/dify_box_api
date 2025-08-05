import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Dict
import os

# 创建logs目录
Path("logs").mkdir(exist_ok=True)

class DailyFileHandler(logging.Handler):
    """每日自动创建新日志文件的处理器"""
    
    def __init__(self, base_filename, encoding='utf-8'):
        super().__init__()
        self.base_filename = base_filename
        self.encoding = encoding
        self.current_date = None
        self.current_handler = None
        self.formatter = None  # 将在setup_logger中设置
        self._update_handler()
    
    def _update_handler(self):
        """更新或创建当天的日志文件处理器"""
        today = datetime.now().strftime('%Y%m%d')
        
        if today != self.current_date:
            # 关闭旧的处理器
            if self.current_handler:
                self.current_handler.close()
            
            # 创建新的文件名
            log_dir = os.path.dirname(self.base_filename)
            base_name = os.path.basename(self.base_filename)
            name_parts = os.path.splitext(base_name)
            
            # 新文件名格式: meeting_analysis_20250804.log
            new_filename = os.path.join(log_dir, f"{name_parts[0]}_{today}{name_parts[1]}")
            
            # 创建新的文件处理器
            self.current_handler = logging.FileHandler(new_filename, encoding=self.encoding)
            if self.formatter:
                self.current_handler.setFormatter(self.formatter)
            self.current_handler.setLevel(self.level)
            
            self.current_date = today
    
    def emit(self, record):
        """发送日志记录"""
        self._update_handler()
        if self.current_handler:
            self.current_handler.emit(record)
    
    def setFormatter(self, fmt):
        """设置格式化器"""
        self.formatter = fmt
        super().setFormatter(fmt)
        if self.current_handler:
            self.current_handler.setFormatter(fmt)
    
    def close(self):
        """关闭处理器"""
        if self.current_handler:
            self.current_handler.close()
        super().close()

def setup_logger(name: str = "meeting_analysis") -> logging.Logger:
    """设置日志记录器"""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 传统日志格式
    log_format = '%(asctime)s - %(name)s - %(levelname)-8s - [%(filename)s:%(lineno)d] - %(funcName)s() - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    formatter = logging.Formatter(log_format, datefmt=date_format)
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    
    # 每日日志文件处理器
    daily_file_handler = DailyFileHandler('logs/meeting_analysis.log')
    daily_file_handler.setLevel(logging.DEBUG)
    daily_file_handler.setFormatter(formatter)
    
    # 错误日志处理器（也按日期命名）
    today = datetime.now().strftime('%Y%m%d')
    error_handler = logging.FileHandler(
        f'logs/errors_{today}.log',
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(funcName)s()\n'
        '%(message)s\n'
        '-' * 80,
        datefmt=date_format
    )
    error_handler.setFormatter(error_formatter)
    
    # 添加处理器
    logger.addHandler(console_handler)
    logger.addHandler(daily_file_handler)
    logger.addHandler(error_handler)
    
    return logger

def log_with_context(logger: logging.Logger, level: str, message: str, **kwargs):
    """带上下文信息的日志记录"""
    # 将上下文信息添加到消息中
    if kwargs:
        context_str = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        full_message = f"{message} | {context_str}"
    else:
        full_message = message
    
    getattr(logger, level.lower())(full_message)

# 创建默认logger
logger = setup_logger()