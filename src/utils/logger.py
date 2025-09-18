# -*- coding: utf-8 -*-
"""
日志记录工具
"""

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

class Logger:
    """日志记录器"""
    
    def __init__(self, name: str = "weak_password_system", 
                 log_dir: str = "logs", level: str = "INFO"):
        """
        初始化日志记录器
        
        Args:
            name: 日志器名称
            log_dir: 日志目录
            level: 日志级别
        """
        self.name = name
        self.log_dir = log_dir
        self.level = getattr(logging, level.upper(), logging.INFO)
        
        # 确保日志目录存在
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger(self.name)
        logger.setLevel(self.level)
        
        # 如果已经设置过handler，直接返回
        if logger.handlers:
            return logger
            
        # 创建格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 文件处理器（轮转日志）
        log_file = os.path.join(self.log_dir, f"{self.name}.log")
        file_handler = RotatingFileHandler(
            log_file, maxBytes=10*1024*1024, backupCount=5, encoding='utf-8'
        )
        file_handler.setLevel(self.level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        return logger
        
    def debug(self, message: str):
        """记录调试信息"""
        self.logger.debug(message)
        
    def info(self, message: str):
        """记录一般信息"""
        self.logger.info(message)
        
    def warning(self, message: str):
        """记录警告信息"""
        self.logger.warning(message)
        
    def error(self, message: str):
        """记录错误信息"""
        self.logger.error(message)
        
    def critical(self, message: str):
        """记录严重错误"""
        self.logger.critical(message)

# 全局日志记录器
system_logger = Logger()
