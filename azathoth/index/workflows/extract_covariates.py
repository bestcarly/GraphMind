


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于协变量提取工作流,通过LLM从文本单元中提取声明、事实等结构化协变量信息,为知识图谱提供丰富的语义标注.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from typing import Any
from uuid import uuid4

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import AsyncType
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.data_model.schemas import COVARIATES_FINAL_COLUMNS
from azathoth.index.operations.extract_covariates.extract_covariates import (
    extract_covariates as extractor,
)
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行协变量提取工作流.
    
    该函数从文本单元中提取协变量信息(如声明、事实等),使用配置的LLM模型进行智能提取,
    为知识图谱添加丰富的语义标注和结构化信息.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含协变量提取配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含提取的协变量DataFrame的工作流输出.
    """
    # 加载文本单元数据
    text_units = await load_table_from_storage("text_units", context.storage)

    # 获取协变量提取的LLM配置
    extract_claims_llm_settings = config.get_language_model_config(
        config.extract_claims.model_id
    )
    # 解析提取策略配置
    extraction_strategy = config.extract_claims.resolved_strategy(
        config.root_dir, extract_claims_llm_settings
    )

    # 设置异步执行模式和并发线程数
    async_mode = extract_claims_llm_settings.async_mode
    num_threads = extract_claims_llm_settings.concurrent_requests

    # 执行协变量提取操作
    output = await extract_covariates(
        text_units,
        context.callbacks,
        context.cache,
        "claim",
        extraction_strategy,
        async_mode=async_mode,
        entity_types=None,
        num_threads=num_threads,
    )

    # 将提取结果写入存储
    await write_table_to_storage(output, "covariates", context.storage)

    return WorkflowFunctionOutput(result=output)


async def extract_covariates(
    text_units: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    covariate_type: str,
    extraction_strategy: dict[str, Any] | None,
    async_mode: AsyncType = AsyncType.AsyncIO,
    entity_types: list[str] | None = None,
    num_threads: int = 4,
) -> pd.DataFrame:
    """
    从文本单元中提取协变量信息并格式化输出.
    
    该函数使用LLM从文本内容中提取结构化的协变量信息,如声明、事实、断言等,
    并为每个协变量分配唯一ID,生成符合最终输出格式的数据表.
    
    参数:
        text_units (pd.DataFrame): 包含文本内容的文本单元数据表.
        callbacks (WorkflowCallbacks): 工作流回调对象,用于进度追踪和日志记录.
        cache (PipelineCache): 流水线缓存对象,用于缓存LLM响应.
        covariate_type (str): 协变量类型,如"claim"表示声明类型.
        extraction_strategy (dict[str, Any] | None): LLM提取策略配置.
        async_mode (AsyncType): 异步执行模式,默认为AsyncIO.
        entity_types (list[str] | None): 实体类型过滤列表,可选.
        num_threads (int): 并发线程数,默认为4.
    
    返回:
        pd.DataFrame: 包含提取协变量信息的格式化数据表.
    """
    # 重新分配ID字段,因为输出时会被协变量ID覆盖
    # 这样也确保text_unit_id被复制到输出的协变量表中
    text_units["text_unit_id"] = text_units["id"]
    
    # 调用协变量提取器进行实际提取
    covariates = await extractor(
        input=text_units,
        callbacks=callbacks,
        cache=cache,
        column="text",
        covariate_type=covariate_type,
        strategy=extraction_strategy,
        async_mode=async_mode,
        entity_types=entity_types,
        num_threads=num_threads,
    )
    
    # 清理临时字段,避免污染全局数据
    text_units.drop(columns=["text_unit_id"], inplace=True)
    
    # 为每个协变量生成唯一ID
    covariates["id"] = covariates["covariate_type"].apply(lambda _x: str(uuid4()))
    # 生成人类可读的序号ID
    covariates["human_readable_id"] = covariates.index + 1

    # 返回符合最终列规范的协变量数据
    return covariates.loc[:, COVARIATES_FINAL_COLUMNS]
