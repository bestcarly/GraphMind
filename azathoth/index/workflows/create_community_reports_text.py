"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建社区报告文本的工作流实现,负责基于社区结构和文本单元生成详细的社区摘要报告,为快速模式的知识图谱构建提供支持.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.defaults import azathoth_config_defaults
from azathoth.config.enums import AsyncType
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.finalize_community_reports import (
    finalize_community_reports,
)
from azathoth.index.operations.summarize_communities.explode_communities import (
    explode_communities,
)
from azathoth.index.operations.summarize_communities.summarize_communities import (
    summarize_communities,
)
from azathoth.index.operations.summarize_communities.text_unit_context.context_builder import (
    build_level_context,
    build_local_context,
)
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage

log = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    转换社区报告的所有步骤.
    
    该工作流负责:
    1. 从存储中加载实体、社区和文本单元数据;
    2. 配置LLM参数和摘要策略;
    3. 基于文本单元为每个社区生成详细摘要报告;
    4. 保存最终的社区报告到存储.
    
    此工作流专为快速模式设计,通过文本单元而非图结构生成社区报告.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含社区报告相关配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、回调等.
    
    返回:
        WorkflowFunctionOutput: 包含社区报告数据的工作流输出.
    """
    entities = await load_table_from_storage("entities", context.storage)
    communities = await load_table_from_storage("communities", context.storage)
    text_units = await load_table_from_storage("text_units", context.storage)

    # 获取社区报告LLM配置
    community_reports_llm_settings = config.get_language_model_config(
        config.community_reports.model_id
    )
    async_mode = community_reports_llm_settings.async_mode
    num_threads = community_reports_llm_settings.concurrent_requests
    summarization_strategy = config.community_reports.resolved_strategy(
        config.root_dir, community_reports_llm_settings
    )

    # 创建基于文本的社区报告
    output = await create_community_reports_text(
        entities,
        communities,
        text_units,
        context.callbacks,
        context.cache,
        summarization_strategy,
        async_mode=async_mode,
        num_threads=num_threads,
    )

    await write_table_to_storage(output, "community_reports", context.storage)

    return WorkflowFunctionOutput(result=output)


async def create_community_reports_text(
    entities: pd.DataFrame,
    communities: pd.DataFrame,
    text_units: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    summarization_strategy: dict,
    async_mode: AsyncType = AsyncType.AsyncIO,
    num_threads: int = 4,
) -> pd.DataFrame:
    """
    创建基于文本的社区报告的核心处理函数.
    
    该函数执行以下步骤:
    1. 将社区和实体数据展开为节点结构;
    2. 配置摘要策略,使用文本提示模板;
    3. 基于文本单元构建每个社区的本地上下文;
    4. 使用LLM为每个社区生成摘要报告;
    5. 完成报告的最终处理和格式化.
    
    参数:
        entities (pd.DataFrame): 实体数据框,包含实体的基本信息.
        communities (pd.DataFrame): 社区数据框,包含社区结构和关系.
        text_units (pd.DataFrame): 文本单元数据框,包含原始文本内容.
        callbacks (WorkflowCallbacks): 工作流回调对象,用于进度报告.
        cache (PipelineCache): 缓存实例,用于存储LLM响应结果.
        summarization_strategy (dict): 摘要策略配置,包含提示模板和参数.
        async_mode (AsyncType): 异步执行模式,默认为AsyncIO.
        num_threads (int): 并发线程数,控制并行处理的线程数量,默认为4.
    
    返回:
        pd.DataFrame: 包含社区报告详细信息的数据框,包含摘要、标题等内容.
    """
    # 将社区和实体展开为节点结构
    nodes = explode_communities(communities, entities)

    # 配置摘要策略,使用文本提示模板
    summarization_strategy["extraction_prompt"] = summarization_strategy["text_prompt"]

    # 获取最大输入长度配置
    max_input_length = summarization_strategy.get(
        "max_input_length", azathoth_config_defaults.community_reports.max_input_length
    )

    # 基于文本单元构建每个社区的本地上下文
    local_contexts = build_local_context(
        communities, text_units, nodes, max_input_length
    )

    # 使用LLM为每个社区生成摘要报告
    community_reports = await summarize_communities(
        nodes,
        communities,
        local_contexts,
        build_level_context,
        callbacks,
        cache,
        summarization_strategy,
        max_input_length=max_input_length,
        async_mode=async_mode,
        num_threads=num_threads,
    )

    # 完成社区报告的最终处理
    return finalize_community_reports(community_reports, communities)
