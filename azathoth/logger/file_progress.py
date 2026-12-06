"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了基于文件的进度日志记录器,将进度信息和日志输出到指定文件.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
from pathlib import Path
from typing import Optional

from azathoth.logger.base import ProgressLogger
from azathoth.logger.progress import Progress


class FileProgressLogger(ProgressLogger):
    """
    基于文件的进度日志记录器.
    
    该类实现了ProgressLogger接口,将进度信息和各种日志消息输出到指定的文件。
    主要用于需要持久化记录进度信息的场景,如长时间运行的任务、批处理作业等.
    
    Attributes :
        prefix: 日志前缀,用于标识不同的进度任务
        verbose: 是否启用详细日志模式
        log_file: 日志文件路径
        logger: Python标准logging模块的logger实例
    """

    def __init__(
        self,
        prefix: str,
        log_file: Optional[Path] = None,
        verbose: bool = False
    ):
        """
        创建文件进度日志记录器.
        
        初始化日志记录器,配置文件输出、日志格式等。如果未指定日志文件路径,
        则使用默认路径./logs/azathoth.log.
        
        Args:
            prefix: 日志前缀,用于区分不同的进度任务
            log_file: 日志文件路径,None表示使用默认路径
            verbose: 是否启用详细日志模式,影响日志级别
        """
        self.prefix = prefix
        self.verbose = verbose
        
        # 设置默认日志文件路径
        if log_file is None:
            log_file = Path("./logs/azathoth.log")
        
        self.log_file = Path(log_file)
        
        # 确保日志目录存在
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 配置文件日志记录器
        self.logger = logging.getLogger(f"azathoth.{prefix}")
        
        # 清除已有的处理器,避免重复日志
        self.logger.handlers.clear()
        
        # 创建文件处理器
        file_handler = logging.FileHandler(self.log_file, mode="a", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
        
        # 设置日志格式
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(formatter)
        
        # 添加处理器
        self.logger.addHandler(file_handler)
        self.logger.setLevel(logging.DEBUG if verbose else logging.INFO)
        
        # 记录初始化信息
        self.logger.info("文件日志记录器已启动: %s", prefix)
        self.logger.info("日志文件路径: %s", self.log_file.absolute())

    def __call__(self, update: Progress) -> None:
        """
        更新进度信息.
        
        将进度更新信息写入日志文件,包括进度描述、百分比或完成数量等信息.
        
        Args:
            update: 进度更新对象,包含进度描述、完成状态等信息
        """
        if update.description:
            progress_msg = f"进度更新: {update.description}"
        else:
            progress_msg = "进度更新"
            
        if update.percent is not None:
            progress_msg += f" ({update.percent:.1%})"
        elif update.completed_items is not None and update.total_items is not None:
            progress_msg += f" ({update.completed_items}/{update.total_items})"
            
        self.logger.info(progress_msg)

    def dispose(self) -> None:
        """
        释放日志记录器资源.
        
        关闭所有日志处理器并清理资源,确保日志文件正确关闭.
        """
        self.logger.info("日志记录器已关闭: %s", self.prefix)
        # 关闭所有处理器
        for handler in self.logger.handlers:
            handler.close()
            self.logger.removeHandler(handler)

    def child(self, prefix: str, transient: bool = True) -> ProgressLogger:
        """
        创建子进度日志记录器.
        
        创建一个新的FileProgressLogger实例作为子进度记录器,
        子记录器的前缀会包含父记录器的前缀.
        
        Args:
            prefix: 子进度条的前缀文本
            transient: 是否为临时进度条(在此实现中未使用)
            
        Returns :
            FileProgressLogger: 新创建的子进度记录器实例
        """
        child_prefix = f"{self.prefix}.{prefix}"
        return FileProgressLogger(child_prefix, self.log_file, self.verbose)

    def force_refresh(self) -> None:
        """
        强制刷新显示.
        
        对文件日志记录器无需特殊刷新操作,此方法为空实现.
        """
        pass

    def stop(self) -> None:
        """
        停止日志记录器.
        
        记录停止信息到日志文件,但不释放资源.
        """
        self.logger.info("日志记录器已停止: %s", {self.prefix})

    def error(self, message: str) -> None:
        """
        记录错误消息.
        
        将错误消息以ERROR级别写入日志文件.
        
        Args:
            message: 错误消息文本
        """
        self.logger.error("❌ %s ",{message})

    def warning(self, message: str) -> None:
        """
        记录警告消息.
        
        将警告消息以WARNING级别写入日志文件.
        
        Args:
            message: 警告消息文本
        """
        self.logger.warning("⚠️ %s", {message})

    def info(self, message: str) -> None:
        """
        记录信息消息.
        
        将信息消息以INFO级别写入日志文件.
        
        Args:
            message: 信息消息文本
        """
        self.logger.info("ℹ️ %s", {message})

    def success(self, message: str) -> None:
        """
        记录成功消息.
        
        将成功消息以INFO级别写入日志文件.
        
        Args:
            message: 成功消息文本
        """
        self.logger.info("🚀 %s", {message})