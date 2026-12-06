"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义Pipeline运行结果的数据模型, 用于记录工作流名称、执行结果、流程状态与错误信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass
from typing import Any

from azathoth.index.typing.state import PipelineState


@dataclass
class PipelineRunResult:
    """
    Pipeline运行结果的数据类.

    用于封装单个工作流执行完成后的关键信息, 包含工作流名称、返回结果、流程上下文状态以及错误集合等.
    """

    workflow: str
    """已执行工作流的名称."""

    result: Any | None
    """工作流函数的返回结果. 该值仅用于后续日志记录或调试, 官方产出应由各工作流写入统一存储."""

    state: PipelineState
    """流程上下文状态对象."""

    errors: list[BaseException] | None
    """执行期间收集的异常列表, 无异常时为None或空列表."""
