"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了流水线工作流的类型系统,包含工作流函数的输出格式、函数签名和工作流元组定义,为工作流的标准化提供类型支持.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.context import PipelineRunContext


@dataclass
class WorkflowFunctionOutput:
    """
    工作流函数结果的数据容器.
    
    该类封装了工作流执行的输出结果,提供标准化的返回格式.
    虽然result字段可以包含任意数据,但主要用于下游日志记录,
    工作流函数应该将正式输出写入提供的存储中.
    """

    result: Any | None
    """
    工作流函数的执行结果,可以是任意类型的数据或None.
    此字段主要用于下游的日志记录和调试,工作流的正式输出应通过存储系统持久化.
    """


WorkflowFunction = Callable[
    [GraphRagConfig, PipelineRunContext],
    Awaitable[WorkflowFunctionOutput],
]
"""
工作流函数的标准类型定义.

这是一个可调用对象,接受配置和上下文作为参数,返回异步的工作流输出结果.
所有工作流函数都必须遵循此签名:

参数:
    - GraphRagConfig: 图形RAG配置对象,包含工作流执行所需的配置信息
    - PipelineRunContext: 流水线运行上下文,提供存储、缓存、回调等资源

返回:
    - Awaitable[WorkflowFunctionOutput]: 异步返回工作流执行结果
"""

Workflow = tuple[str, WorkflowFunction]
"""
工作流元组类型定义.

由工作流名称(字符串)和工作流函数组成的元组,用于在流水线中标识和执行工作流.

结构:
    - str: 工作流的唯一标识名称,用于注册和引用
    - WorkflowFunction: 工作流的具体执行函数
"""
