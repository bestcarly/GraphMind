"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建社区报告的工作流实现,负责基于图结构和实体关系生成详细的社区摘要报告,为标准模式的知识图谱构建提供支持.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

import azathoth.data_model.schemas as schemas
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
from azathoth.index.operations.summarize_communities.graph_context.context_builder import (
    build_level_context,
    build_local_context,
)
from azathoth.index.operations.summarize_communities.summarize_communities import (
    summarize_communities,
)
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import (
    load_table_from_storage,
    storage_has_table,
    write_table_to_storage,
)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    转换社区报告的所有步骤.
    
    该工作流负责:
    1. 从存储中加载关系、实体、社区和声明数据;
    2. 配置LLM参数和摘要策略;
    3. 基于图结构为每个社区生成详细摘要报告;
    4. 保存最终的社区报告到存储.
    
    此工作流专为标准模式设计,通过图结构而非单纯文本生成社区报告.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含社区报告相关配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、回调等.
    
    返回:
        WorkflowFunctionOutput: 包含社区报告数据的工作流输出.
    """
    edges = await load_table_from_storage("relationships", context.storage)
    entities = await load_table_from_storage("entities", context.storage)
    communities = await load_table_from_storage("communities", context.storage)
    
    # 检查是否启用声明抽取并加载声明数据
    claims = None
    if config.extract_claims.enabled and await storage_has_table(
        "covariates", context.storage
    ):
        claims = await load_table_from_storage("covariates", context.storage)

    # 获取社区报告LLM配置
    community_reports_llm_settings = config.get_language_model_config(
        config.community_reports.model_id
    )
    async_mode = community_reports_llm_settings.async_mode
    num_threads = community_reports_llm_settings.concurrent_requests
    summarization_strategy = config.community_reports.resolved_strategy(
        config.root_dir, community_reports_llm_settings
    )

    # 创建基于图结构的社区报告
    output = await create_community_reports(
        edges_input=edges,
        entities=entities,
        communities=communities,
        claims_input=claims,
        callbacks=context.callbacks,
        cache=context.cache,
        summarization_strategy=summarization_strategy,
        async_mode=async_mode,
        num_threads=num_threads,
        business_logger=getattr(context, 'business_logger', None),  # 传递BusinessLogger
    )

    await write_table_to_storage(output, "community_reports", context.storage)

    return WorkflowFunctionOutput(result=output)


async def create_community_reports(
    edges_input: pd.DataFrame,
    entities: pd.DataFrame,
    communities: pd.DataFrame,
    claims_input: pd.DataFrame | None,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    summarization_strategy: dict,
    async_mode: AsyncType = AsyncType.AsyncIO,
    num_threads: int = 4,
    business_logger=None,  # 新增BusinessLogger支持
) -> pd.DataFrame:
    """
    创建基于图结构的社区报告的核心处理函数.
    
    该函数执行以下步骤:
    1. 将社区和实体数据展开为节点结构;
    2. 预处理节点、边和声明数据,创建详细信息字典;
    3. 配置摘要策略,使用图结构提示模板;
    4. 基于图结构构建每个社区的本地上下文;
    5. 使用LLM为每个社区生成摘要报告;
    6. 完成报告的最终处理和格式化.
    
    参数:
        edges_input (pd.DataFrame): 边/关系数据框,包含实体间的连接信息.
        entities (pd.DataFrame): 实体数据框,包含实体的基本信息.
        communities (pd.DataFrame): 社区数据框,包含社区结构和关系.
        claims_input (pd.DataFrame | None): 声明数据框,包含抽取的声明信息,可为None.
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

    # 预处理节点、边和声明数据
    nodes = _prep_nodes(nodes)
    edges = _prep_edges(edges_input)

    claims = None
    if claims_input is not None:
        claims = _prep_claims(claims_input)

    # 配置摘要策略,使用图结构提示模板
    summarization_strategy["extraction_prompt"] = summarization_strategy["graph_prompt"]

    # 获取最大输入长度配置
    max_input_length = summarization_strategy.get(
        "max_input_length", azathoth_config_defaults.community_reports.max_input_length
    )

    # 基于图结构构建每个社区的本地上下文
    local_contexts = build_local_context(
        nodes,
        edges,
        claims,
        callbacks,
        max_input_length,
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
        business_logger=business_logger,  # 传递BusinessLogger
    )

    # 完成社区报告的最终处理
    return finalize_community_reports(community_reports, communities)


def _prep_nodes(input: pd.DataFrame) -> pd.DataFrame:
    """
    预处理节点数据,填充缺失描述并创建节点详细信息.
    
    该函数对节点数据进行标准化处理:
    1. 填充缺失的描述字段为"No Description";
    2. 创建NODE_DETAILS列,包含节点的完整详细信息.
    
    参数:
        input (pd.DataFrame): 输入的节点数据框.
    
    返回:
        pd.DataFrame: 处理后的节点数据框,包含NODE_DETAILS列.
    """
    # 填充缺失的描述值
    input.loc[:, schemas.DESCRIPTION] = input.loc[:, schemas.DESCRIPTION].fillna(
        "No Description"
    )

    # 创建节点详细信息列
    input.loc[:, schemas.NODE_DETAILS] = input.loc[
        :,
        [
            schemas.SHORT_ID,
            schemas.TITLE,
            schemas.DESCRIPTION,
            schemas.NODE_DEGREE,
        ],
    ].to_dict(orient="records")

    return input


def _prep_edges(input: pd.DataFrame) -> pd.DataFrame:
    """
    预处理边数据,填充缺失描述并创建边详细信息.
    
    该函数对边数据进行标准化处理:
    1. 填充缺失的描述字段为"No Description";
    2. 创建EDGE_DETAILS列,包含边的完整详细信息.
    
    参数:
        input (pd.DataFrame): 输入的边数据框.
    
    返回:
        pd.DataFrame: 处理后的边数据框,包含EDGE_DETAILS列.
    """
    # 填充缺失的描述
    input.fillna(value={schemas.DESCRIPTION: "No Description"}, inplace=True)

    # 创建边详细信息列
    input.loc[:, schemas.EDGE_DETAILS] = input.loc[
        :,
        [
            schemas.SHORT_ID,
            schemas.EDGE_SOURCE,
            schemas.EDGE_TARGET,
            schemas.DESCRIPTION,
            schemas.EDGE_DEGREE,
        ],
    ].to_dict(orient="records")

    return input


def _prep_claims(input: pd.DataFrame) -> pd.DataFrame:
    """
    预处理声明数据,填充缺失描述并创建声明详细信息.
    
    该函数对声明数据进行标准化处理:
    1. 填充缺失的描述字段为"No Description";
    2. 创建CLAIM_DETAILS列,包含声明的完整详细信息.
    
    参数:
        input (pd.DataFrame): 输入的声明数据框.
    
    返回:
        pd.DataFrame: 处理后的声明数据框,包含CLAIM_DETAILS列.
    """
    # 填充缺失的描述
    input.fillna(value={schemas.DESCRIPTION: "No Description"}, inplace=True)

    # 创建声明详细信息列
    input.loc[:, schemas.CLAIM_DETAILS] = input.loc[
        :,
        [
            schemas.SHORT_ID,
            schemas.CLAIM_SUBJECT,
            schemas.TYPE,
            schemas.CLAIM_STATUS,
            schemas.DESCRIPTION,
        ],
    ].to_dict(orient="records")

    return input
