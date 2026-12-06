"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了Azathoth提示调优相关的类型和枚举。

作者:yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from enum import Enum


class DocSelectionType(str, Enum):
    """要使用的文档选择类型."""

    ALL = "all"
    RANDOM = "random"
    TOP = "top"
    AUTO = "auto"

    def __str__(self):
        """返回枚举值的字符串表示形式."""
        return self.value
