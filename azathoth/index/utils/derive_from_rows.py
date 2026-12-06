"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供DataFrame行级异步转换功能, 支持并行处理和错误处理机制.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

import asyncio
import inspect
import logging
import traceback
from collections.abc import Awaitable, Callable, Coroutine, Hashable
from typing import Any, TypeVar, cast

import pandas as pd

from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import AsyncType
from azathoth.logger.progress import progress_ticker

logger = logging.getLogger(__name__)
ItemType = TypeVar("ItemType")


class ParallelizationError(ValueError):
    """
    并行处理异常类, 用于处理并行转换过程中的错误.
    
    该类封装了并行处理过程中的错误信息:
    1. 错误数量统计: 记录发生的错误总数;
    2. 错误示例: 提供具体的错误信息用于调试;
    3. 友好的错误消息: 提供清晰的错误描述.
    """

    def __init__(self, num_errors: int, example: str | None = None):
        """
        初始化并行处理异常.
        
        参数:
            num_errors (int): 发生的错误数量.
            example (str | None): 错误示例信息, 用于调试.
        """
        msg = f"{num_errors} Errors occurred while running parallel transformation, could not complete!"
        if example:
            msg += f"\nExample error: {example}"
        super().__init__(msg)


async def derive_from_rows(
    input: pd.DataFrame,
    transform: Callable[[pd.Series], Awaitable[ItemType]],
    callbacks: WorkflowCallbacks | None = None,
    num_threads: int = 4,
    async_type: AsyncType = AsyncType.AsyncIO,
) -> list[ItemType | None]:
    """
    对DataFrame的每一行应用异步转换函数.
    
    该函数提供了灵活的行级异步处理能力:
    1. 支持多种异步处理模式(AsyncIO/Threaded);
    2. 内置错误处理和进度跟踪;
    3. 可配置的并发线程数;
    4. 支持回调机制进行状态监控.
    
    参数:
        input (pd.DataFrame): 要处理的输入DataFrame.
        transform (Callable[[pd.Series], Awaitable[ItemType]]): 异步转换函数.
        callbacks (WorkflowCallbacks | None): 工作流回调对象, 默认为NoopWorkflowCallbacks.
        num_threads (int): 并发线程数, 默认为4.
        async_type (AsyncType): 异步处理类型, 默认为AsyncIO.
            
    返回:
        list[ItemType | None]: 转换结果列表, 失败的行返回None.
        
    异常:
        ParallelizationError: 当并行处理过程中发生错误时抛出.
        ValueError: 当不支持的异步类型时抛出.
    """
    callbacks = callbacks or NoopWorkflowCallbacks()
    match async_type:
        case AsyncType.AsyncIO:
            return await derive_from_rows_asyncio(
                input, transform, callbacks, num_threads
            )
        case AsyncType.Threaded:
            return await derive_from_rows_asyncio_threads(
                input, transform, callbacks, num_threads
            )
        case _:
            msg = f"Unsupported scheduling type {async_type}"
            raise ValueError(msg)


async def derive_from_rows_asyncio_threads(
    input: pd.DataFrame,
    transform: Callable[[pd.Series], Awaitable[ItemType]],
    callbacks: WorkflowCallbacks,
    num_threads: int | None = 4,
) -> list[ItemType | None]:
    """
    使用线程池进行异步行级转换.
    
    该函数适用于IO密集型操作:
    1. 使用asyncio.to_thread在线程池中执行转换;
    2. 通过信号量控制并发数量;
    3. 保持异步接口的一致性;
    4. 适合CPU密集型或阻塞IO操作.
    
    参数:
        input (pd.DataFrame): 要处理的输入DataFrame.
        transform (Callable[[pd.Series], Awaitable[ItemType]]): 异步转换函数.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        num_threads (int | None): 并发线程数, 默认为4.
            
    返回:
        list[ItemType | None]: 转换结果列表.
    """
    semaphore = asyncio.Semaphore(num_threads or 4)

    async def gather(execute: ExecuteFn[ItemType]) -> list[ItemType | None]:
        tasks = [asyncio.to_thread(execute, row) for row in input.iterrows()]

        async def execute_task(task: Coroutine) -> ItemType | None:
            async with semaphore:
                # 添加1.2秒请求间隔以避免速率限制
                await asyncio.sleep(1.2)
                # fire off the thread
                thread = await task
                return await thread

        return await asyncio.gather(*[execute_task(task) for task in tasks])

    return await _derive_from_rows_base(input, transform, callbacks, gather)


async def derive_from_rows_asyncio(
    input: pd.DataFrame,
    transform: Callable[[pd.Series], Awaitable[ItemType]],
    callbacks: WorkflowCallbacks,
    num_threads: int = 4,
) -> list[ItemType | None]:
    """
    使用纯异步IO进行行级转换.
    
    该函数适用于IO密集型操作:
    1. 使用asyncio.create_task创建异步任务;
    2. 通过信号量控制并发数量;
    3. 适合非阻塞IO操作;
    4. 提供更好的异步性能.
    
    参数:
        input (pd.DataFrame): 要处理的输入DataFrame.
        transform (Callable[[pd.Series], Awaitable[ItemType]]): 异步转换函数.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        num_threads (int): 并发任务数, 默认为4.
            
    返回:
        list[ItemType | None]: 转换结果列表.
    """
    semaphore = asyncio.Semaphore(num_threads or 4)

    async def gather(execute: ExecuteFn[ItemType]) -> list[ItemType | None]:
        async def execute_row_protected(
            row: tuple[Hashable, pd.Series],
        ) -> ItemType | None:
            async with semaphore:
                # 添加1.2秒请求间隔以避免速率限制
                await asyncio.sleep(1.2)
                return await execute(row)

        tasks = [
            asyncio.create_task(execute_row_protected(row)) for row in input.iterrows()
        ]
        return await asyncio.gather(*tasks)

    return await _derive_from_rows_base(input, transform, callbacks, gather)


ItemType = TypeVar("ItemType")

ExecuteFn = Callable[[tuple[Hashable, pd.Series]], Awaitable[ItemType | None]]
GatherFn = Callable[[ExecuteFn], Awaitable[list[ItemType | None]]]


async def _derive_from_rows_base(
    input: pd.DataFrame,
    transform: Callable[[pd.Series], Awaitable[ItemType]],
    callbacks: WorkflowCallbacks,
    gather: GatherFn[ItemType],
) -> list[ItemType | None]:
    """
    行级转换的基础实现函数.
    
    该函数提供了通用的异步行处理框架:
    1. 进度跟踪和错误收集;
    2. 异常处理和错误报告;
    3. 支持自定义的gather策略;
    4. 统一的错误处理机制.
    
    参数:
        input (pd.DataFrame): 要处理的输入DataFrame.
        transform (Callable[[pd.Series], Awaitable[ItemType]]): 异步转换函数.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        gather (GatherFn[ItemType]): 任务收集和执行函数.
            
    返回:
        list[ItemType | None]: 转换结果列表.
        
    异常:
        ParallelizationError: 当处理过程中发生错误时抛出.
    """
    tick = progress_ticker(callbacks.progress, num_total=len(input))
    errors: list[tuple[BaseException, str]] = []

    async def execute(row: tuple[Any, pd.Series]) -> ItemType | None:
        try:
            result = transform(row[1])
            if inspect.iscoroutine(result):
                result = await result
        except Exception as e:  # noqa: BLE001
            errors.append((e, traceback.format_exc()))
            return None
        else:
            return cast("ItemType", result)
        finally:
            tick(1)

    result = await gather(execute)

    tick.done()

    for error, stack in errors:
        callbacks.error("parallel transformation error", error, stack)

    if len(errors) > 0:
        raise ParallelizationError(len(errors), errors[0][1])

    return result
