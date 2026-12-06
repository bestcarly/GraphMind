"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供空值检查工具函数, 用于判断给定值是否为None或NaN.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import math
from typing import Any


def is_null(value: Any) -> bool:
    """
    检查给定值是否为空值.
    
    该函数同时判断两类空值:
    1. None: Python空引用;
    2. NaN: 浮点非数字.
    
    参数:
        value (Any): 要检查的值.
        
    返回:
        bool: 如果值为None或NaN则返回True, 否则返回False.
    """

    def is_none() -> bool:
        """判断值是否为None."""
        return value is None

    def is_nan() -> bool:
        """判断值是否为浮点NaN."""
        return isinstance(value, float) and math.isnan(value)

    return is_none() or is_nan()
