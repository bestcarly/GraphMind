"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了Azathoth系统中可用的日志记录器类型枚举.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""


from enum import Enum


# 注意:此模块中的代码未包含在工厂模块中,因为它会对CLI体验产生负面影响.
class LoggerType(str, Enum):
    """
    日志记录器类型枚举.
    
    定义了Azathoth系统中可用的不同日志记录器类型,
    每种类型对应不同的日志输出方式和格式.
    """

    RICH = "rich"
    """富文本日志记录器,提供彩色输出和进度条显示."""
    
    PRINT = "print"
    """简单打印日志记录器,使用标准print输出."""
    
    FILE = "file"
    """文件日志记录器,将日志写入文件."""
    
    NONE = "none"
    """无日志记录器,不输出任何日志信息."""

    def __str__(self):
        """返回枚举值的字符串表示."""
        return self.value
