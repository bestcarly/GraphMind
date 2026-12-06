"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了日志记录器的工厂类,提供统一的日志创建接口和扩展机制.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

from typing import ClassVar

from azathoth.logger.base import ProgressLogger
from azathoth.logger.file_progress import FileProgressLogger
from azathoth.logger.null_progress import NullProgressLogger
from azathoth.logger.print_progress import PrintProgressLogger
from azathoth.logger.rich_progress import RichProgressLogger
from azathoth.logger.types import LoggerType


class LoggerFactory:
    """
    日志记录器工厂类.
    
    该类提供了统一的日志记录器创建接口,支持多种日志类型的选择和自定义扩展。
    实现了工厂模式,可以根据配置或需求动态创建不同类型的日志记录器.
    
    Attributes :
        logger_types: 自定义日志类型的注册表,用于扩展新的日志实现
    """

    logger_types: ClassVar[dict[str, type]] = {}

    @classmethod
    def register(cls, logger_type: str, logger: type):
        """
        注册自定义日志记录器实现.
        
        允许用户注册自定义的日志记录器类型,实现系统的可扩展性.
        
        Args:
            logger_type: 自定义日志类型的标识符
            logger: 日志记录器类,必须继承自ProgressLogger
        """
        cls.logger_types[logger_type] = logger

    @classmethod
    def create_logger(
        cls, logger_type: LoggerType | str, kwargs: dict | None = None
    ) -> ProgressLogger:
        """
        根据指定类型创建日志记录器.
        
        根据提供的日志类型和参数创建相应的日志记录器实例。
        支持内置类型和自定义类型的创建.
        
        Args:
            logger_type: 日志类型,可以是LoggerType枚举或字符串
            kwargs: 创建日志记录器时传递的参数
            
        Returns :
            ProgressLogger: 创建的日志记录器实例
            
        Note:
            如果指定的日志类型不存在,默认返回NullProgressLogger
        """
        if kwargs is None:
            kwargs = {}
        match logger_type:
            case LoggerType.RICH:
                return RichProgressLogger("Azathoth Indexer ")
            case LoggerType.PRINT:
                return PrintProgressLogger("Azathoth Indexer ")
            case LoggerType.FILE:
                return FileProgressLogger(
                    "Azathoth Indexer",
                    log_file=kwargs.get("log_file"),
                    verbose=kwargs.get("verbose", False)
                )
            case LoggerType.NONE:
                return NullProgressLogger()
            case _:
                if logger_type in cls.logger_types:
                    return cls.logger_types[logger_type](**kwargs)
                # 如果未找到其他日志记录器,则默认返回NullProgressLogger
                return NullProgressLogger()
