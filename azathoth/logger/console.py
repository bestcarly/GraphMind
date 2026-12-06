"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于控制台日志记录器的实现,提供基于控制台输出的简单日志记录功能。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from typing import Any

from azathoth.logger.base import StatusLogger


class ConsoleReporter(StatusLogger):
    """
    控制台日志记录器.
    
    继承自StatusLogger基类,实现基于控制台输出的日志记录功能.
    适用于开发调试、CLI工具和简单的日志输出场景.
    
    Features:
    - 错误日志记录 (红色输出)
    - 警告日志记录 (黄色输出)
    - 普通日志记录 (标准输出)
    - 支持详细信息附加
    """
    
    def error(self, message: str, details: dict[str, Any] | None = None):
        """
        记录错误日志.
        
        Args:
            message (str): 错误消息内容
            details (dict[str, Any] | None): 错误详细信息,可选
        """
        print(message, details)  # noqa T201

    def warning(self, message: str, details: dict[str, Any] | None = None):
        """
        记录警告日志.
        
        使用黄色文字显示警告信息,提高可读性.
        
        Args:
            message (str): 警告消息内容
            details (dict[str, Any] | None): 警告详细信息,可选
        """
        _print_warning(message)

    def log(self, message: str, details: dict[str, Any] | None = None):
        """
        记录普通日志.
        
        Args:
            message (str): 日志消息内容
            details (dict[str, Any] | None): 日志详细信息,可选
        """
        print(message, details)  # noqa T201


def _print_warning(skk):
    """
    内部函数: 以黄色文字格式打印警告信息.
    
    使用ANSI转义序列实现颜色输出,增强警告信息的视觉识别度.
    
    Args:
        skk (str): 要打印的警告消息
    """
    print(f"\033[93m {skk}\033[00m")  # noqa T201
