"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义流程状态类型别名, 用于在各处理阶段传递与共享状态数据.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from typing import Any

# 流程状态映射类型别名, 键与值均为任意类型.
PipelineState = dict[Any, Any]
