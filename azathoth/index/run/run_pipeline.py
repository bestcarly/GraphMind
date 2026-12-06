


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块是流水线运行的核心引擎,提供标准索引和增量索引两种运行模式,支持异步迭代执行工作流,包含完整的错误处理和状态管理机制.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
import re
import time
import traceback
from collections.abc import AsyncIterable
from dataclasses import asdict

import pandas as pd

from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.input.factory import create_input
from azathoth.index.run.utils import create_run_context
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.pipeline import Pipeline
from azathoth.index.typing.pipeline_run_result import PipelineRunResult
from azathoth.index.update.incremental_index import get_delta_docs
from azathoth.logger.base import ProgressLogger
from azathoth.logger.progress import Progress
from azathoth.storage.pipeline_storage import PipelineStorage
from azathoth.utils.api import create_cache_from_config, create_storage_from_config
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage

# 获取模块标准日志记录器
log = logging.getLogger(__name__)


async def run_pipeline(
    pipeline: Pipeline,
    config: GraphRagConfig,
    callbacks: WorkflowCallbacks,
    logger: ProgressLogger,
    is_update_run: bool = False,
    business_logger=None,  # 新增BusinessLogger支持
) -> AsyncIterable[PipelineRunResult]:
    """
    运行流水线的核心函数,支持标准索引和增量索引两种模式.
    
    该函数是流水线运行的主入口,根据is_update_run参数决定运行模式:
    - 标准模式: 处理全部数据,执行完整的索引流程
    - 增量模式: 只处理新增数据,执行增量更新流程
    
    参数:
        pipeline (Pipeline): 要执行的流水线对象,包含所有工作流定义.
        config (GraphRagConfig): 图RAG配置对象,包含所有系统配置.
        callbacks (WorkflowCallbacks): 工作流回调对象,用于状态通知.
        logger (ProgressLogger): 进度日志记录器,用于用户友好的进度显示.
        is_update_run (bool): 是否为增量更新模式,默认为False.
    
    返回:
        AsyncIterable[PipelineRunResult]: 异步迭代器,逐个返回每个工作流的执行结果.
    
    注意:
        - 增量模式会创建时间戳子存储,用于版本管理
        - 标准模式处理完整数据集
        - 两种模式都支持有状态的工作流恢复
    """
    root_dir = config.root_dir

    # 根据配置创建存储和缓存对象
    storage = create_storage_from_config(config.output)
    cache = create_cache_from_config(config.cache, root_dir)

    # 创建输入数据集
    dataset = await create_input(config.input, logger, root_dir)

    # 加载现有状态 用于有状态的工作流恢复
    state_json = await storage.get("context.json")
    state = json.loads(state_json) if state_json else {}

    if is_update_run:
        logger.info("运行增量索引模式")

        # 获取增量文档数据
        delta_dataset = await get_delta_docs(dataset, storage)

        # 检查增量数据集是否为空
        if delta_dataset.new_inputs.empty:
            warning_msg = "增量索引未发现新文档,退出执行."
            logger.warning(warning_msg)
        else:
            # 创建增量更新存储
            update_storage = create_storage_from_config(config.update_index_output)
            # 使用时间戳创建子存储,用于存储新的子集索引,后续会与之前的索引合并
            update_timestamp = time.strftime("%Y%m%d-%H%M%S")
            timestamped_storage = update_storage.child(update_timestamp)
            delta_storage = timestamped_storage.child("delta")
            # 将之前的输出复制到备份文件夹,以便后续与旧索引合并
            previous_storage = timestamped_storage.child("previous")
            await _copy_previous_output(storage, previous_storage)

            # 将更新时间戳保存到状态中
            state["update_timestamp"] = update_timestamp

            # 创建增量更新的运行上下文
            context = create_run_context(
                storage=delta_storage, cache=cache, callbacks=callbacks, state=state
            )

            # 对新文档运行流水线
            async for table in _run_pipeline(
                pipeline=pipeline,
                config=config,
                dataset=delta_dataset.new_inputs,
                logger=logger,
                context=context,
            ):
                yield table

            logger.success("新文档工作流执行完成.")

    else:
        logger.info("运行标准索引模式")

        # 创建标准索引的运行上下文
        context = create_run_context(
            storage=storage, cache=cache, callbacks=callbacks, state=state
        )
        
        # 设置业务日志记录器
        if business_logger:
            context.business_logger = business_logger

        # 对全部数据集运行流水线
        async for table in _run_pipeline(
            pipeline=pipeline,
            config=config,
            dataset=dataset,
            logger=logger,
            context=context,
        ):
            yield table


async def _run_pipeline(
    pipeline: Pipeline,
    config: GraphRagConfig,
    dataset: pd.DataFrame,
    logger: ProgressLogger,
    context: PipelineRunContext,
) -> AsyncIterable[PipelineRunResult]:
    """
    执行流水线的内部函数,处理工作流的实际执行和错误处理.
    
    该函数负责执行流水线中的每个工作流,包括进度跟踪、错误处理、
    统计信息收集和状态管理.
    
    参数:
        pipeline (Pipeline): 要执行的流水线对象,包含所有工作流.
        config (GraphRagConfig): 图RAG配置对象.
        dataset (pd.DataFrame): 要处理的数据集.
        logger (ProgressLogger): 进度日志记录器.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        AsyncIterable[PipelineRunResult]: 异步迭代器,返回每个工作流的执行结果.
    """
    start_time = time.time()

    log.info("最终加载的行数: %s", len(dataset))
    context.stats.num_documents = len(dataset)
    last_workflow = "starting documents"

    try:
        # 保存初始状态和统计信息
        await _dump_json(context)
        await write_table_to_storage(dataset, "documents", context.storage)

        # 遍历并执行流水线中的每个工作流
        for name, workflow_function in pipeline.run():
            last_workflow = name
            progress = logger.child(name, transient=False)
            context.callbacks.workflow_start(name, None)
            work_time = time.time()
            
            # 执行工作流函数
            result = await workflow_function(config, context)
            progress(Progress(percent=1))
            context.callbacks.workflow_end(name, result)
            
            # 返回工作流执行结果
            yield PipelineRunResult(
                workflow=name, result=result.result, state=context.state, errors=None
            )

            # 记录工作流执行时间
            context.stats.workflows[name] = {"overall": time.time() - work_time}

        # 计算总运行时间并保存最终状态
        context.stats.total_runtime = time.time() - start_time
        await _dump_json(context)

    except Exception as e:
        # 处理工作流执行异常
        log.exception("执行工作流时发生错误 %s", last_workflow)
        context.callbacks.error("流水线运行错误!", e, traceback.format_exc())
        yield PipelineRunResult(
            workflow=last_workflow, result=None, state=context.state, errors=[e]
        )


async def _dump_json(context: PipelineRunContext) -> None:
    """
    将统计信息和上下文状态保存到存储中.
    
    该函数将流水线的统计信息和运行状态以JSON格式保存到存储中,
    用于后续的分析和状态恢复.
    
    参数:
        context (PipelineRunContext): 流水线运行上下文.
    """
    await context.storage.set(
        "stats.json", json.dumps(asdict(context.stats), indent=4, ensure_ascii=False)
    )
    await context.storage.set(
        "context.json", json.dumps(context.state, indent=4, ensure_ascii=False)
    )


async def _copy_previous_output(
    storage: PipelineStorage,
    copy_storage: PipelineStorage,
):
    """
    复制之前的输出文件到备份存储中.
    
    该函数在增量更新时将之前的输出文件复制到备份存储中,
    以便后续与旧索引进行合并操作.
    
    参数:
        storage (PipelineStorage): 源存储对象.
        copy_storage (PipelineStorage): 目标备份存储对象.
    """
    # 查找所有Parquet文件并复制到备份存储
    for file in storage.find(re.compile(r"\.parquet$")):
        base_name = file[0].replace(".parquet", "")
        table = await load_table_from_storage(base_name, storage)
        await write_table_to_storage(table, base_name, copy_storage)
