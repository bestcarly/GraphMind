"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了日志和进度报告系统的基础抽象类,为整个日志系统提供统一的接口规范。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from abc import ABC, abstractmethod
from typing import Any

from azathoth.logger.progress import Progress


class StatusLogger(ABC):
    """
    状态日志记录器抽象基类.
    
    定义了日志记录系统的基础接口,用于记录管道处理过程中的状态更新.
    所有具体的日志记录器实现都必须继承此类并实现其抽象方法.
    
    Features:
    - 错误日志记录
    - 警告日志记录
    - 普通日志记录
    - 支持详细信息附加
    """

    @abstractmethod
    def error(self, message: str, details: dict[str, Any] | None = None):
        """
        记录错误日志.
        
        Args:
            message (str): 错误消息内容
            details (dict[str, Any] | None): 错误详细信息,可选
        """

    @abstractmethod
    def warning(self, message: str, details: dict[str, Any] | None = None):
        """
        记录警告日志.
        
        Args:
            message (str): 警告消息内容
            details (dict[str, Any] | None): 警告详细信息,可选
        """

    @abstractmethod
    def log(self, message: str, details: dict[str, Any] | None = None):
        """
        记录普通日志.
        
        Args:
            message (str): 日志消息内容
            details (dict[str, Any] | None): 日志详细信息,可选
        """


class ProgressLogger(ABC):
    """
    进度日志记录器抽象基类.
    
    用于报告工作流处理进度的抽象接口,支持进度条等可视化机制.
    提供了完整的进度跟踪和日志记录功能,支持层级结构和实时更新.
    
    Features:
    - 进度更新回调
    - 资源释放管理
    - 子进度条创建
    - 强制刷新机制
    - 停止控制
    - 多级别日志记录
    """

    @abstractmethod
    def __call__(self, update: Progress):
        """
        更新进度信息.
        
        通过调用方式更新进度,支持实时进度反馈.
        
        Args:
            update (Progress): 进度更新数据
        """

    @abstractmethod
    def dispose(self):
        """
        释放进度日志记录器资源.
        
        清理相关资源,确保内存和系统资源得到正确释放.
        """

    @abstractmethod
    def child(self, prefix: str, transient=True) -> "ProgressLogger":
        """
        创建子进度条.
        
        支持层级进度显示,用于复杂工作流的进度跟踪.
        
        Args:
            prefix (str): 子进度条的前缀标识
            transient (bool): 是否为临时进度条,默认为True
            
        Returns :
            ProgressLogger: 子进度日志记录器实例
        """

    @abstractmethod
    def force_refresh(self) -> None:
        """
        强制刷新进度显示.
        
        立即更新进度条显示,确保进度信息及时反映到用户界面.
        """

    @abstractmethod
    def stop(self) -> None:
        """
        停止进度日志记录器.
        
        结束进度跟踪,清理相关状态和资源.
        """

    @abstractmethod
    def error(self, message: str) -> None:
        """
        记录错误日志.
        
        Args:
            message (str): 错误消息内容
        """

    @abstractmethod
    def warning(self, message: str) -> None:
        """
        记录警告日志.
        
        Args:
            message (str): 警告消息内容
        """

    @abstractmethod
    def info(self, message: str) -> None:
        """
        记录信息日志.
        
        Args:
            message (str): 信息消息内容
        """

    @abstractmethod
    def success(self, message: str) -> None:
        """
        记录成功日志.
        
        Args:
            message (str): 成功消息内容
        """
