


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于文本嵌入生成工作流,为知识图谱中的各类文本内容生成向量嵌入,支持语义相似性搜索和向量检索功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.embeddings import (
    community_full_content_embedding,
    community_summary_embedding,
    community_title_embedding,
    document_text_embedding,
    entity_description_embedding,
    entity_title_embedding,
    relationship_description_embedding,
    text_unit_text_embedding,
)
from azathoth.config.get_embedding_settings import get_embedding_settings
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.embed_text import embed_text
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import (
    load_table_from_storage,
    storage_has_table,
    write_table_to_storage,
)

# 获取模块日志记录器
logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行文本嵌入生成工作流.
    
    该函数为知识图谱中的各类文本内容生成向量嵌入,包括文档、实体、关系、
    文本单元和社区报告等,为后续的语义搜索和向量检索提供基础支持.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含嵌入生成配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含各类嵌入数据的工作流输出.
    """
    # 初始化各类数据表变量
    documents = None
    relationships = None
    text_units = None
    entities = None
    community_reports = None
    
    # 条件加载各类数据表 如果存在
    if await storage_has_table("documents", context.storage):
        documents = await load_table_from_storage("documents", context.storage)
    if await storage_has_table("relationships", context.storage):
        relationships = await load_table_from_storage("relationships", context.storage)
    if await storage_has_table("text_units", context.storage):
        text_units = await load_table_from_storage("text_units", context.storage)
    if await storage_has_table("entities", context.storage):
        entities = await load_table_from_storage("entities", context.storage)
    if await storage_has_table("community_reports", context.storage):
        community_reports = await load_table_from_storage(
            "community_reports", context.storage
        )

    # 获取需要生成嵌入的字段列表和嵌入配置
    embedded_fields = config.embed_text.names
    text_embed = get_embedding_settings(config)

    # 执行文本嵌入生成
    output = await generate_text_embeddings(
        documents=documents,
        relationships=relationships,
        text_units=text_units,
        entities=entities,
        community_reports=community_reports,
        callbacks=context.callbacks,
        cache=context.cache,
        text_embed_config=text_embed,
        embedded_fields=embedded_fields,
        context=context,  # 传递context以获取business_logger
    )

    # 如果启用嵌入快照,保存生成的嵌入数据
    if config.snapshots.embeddings:
        for name, table in output.items():
            await write_table_to_storage(
                table,
                f"embeddings.{name}",
                context.storage,
            )

    return WorkflowFunctionOutput(result=output)


async def generate_text_embeddings(
    documents: pd.DataFrame | None,
    relationships: pd.DataFrame | None,
    text_units: pd.DataFrame | None,
    entities: pd.DataFrame | None,
    community_reports: pd.DataFrame | None,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    text_embed_config: dict,
    embedded_fields: list[str],
    context: "PipelineRunContext" = None,  # 添加context参数以获取business_logger
) -> dict[str, pd.DataFrame]:
    """
    为各类文本内容生成向量嵌入.
    
    该函数根据配置的嵌入字段列表,为不同类型的文本内容生成向量嵌入:
    - 文档文本嵌入
    - 实体标题和描述嵌入  
    - 关系描述嵌入
    - 文本单元嵌入
    - 社区报告标题、摘要和完整内容嵌入
    
    参数:
        documents (pd.DataFrame | None): 文档数据表,可选.
        relationships (pd.DataFrame | None): 关系数据表,可选.
        text_units (pd.DataFrame | None): 文本单元数据表,可选.
        entities (pd.DataFrame | None): 实体数据表,可选.
        community_reports (pd.DataFrame | None): 社区报告数据表,可选.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        cache (PipelineCache): 流水线缓存对象.
        text_embed_config (dict): 文本嵌入配置字典.
        embedded_fields (list[str]): 需要生成嵌入的字段列表.
    
    返回:
        dict[str, pd.DataFrame]: 以嵌入类型为键,包含ID和嵌入向量的DataFrame为值的字典.
    """
    # 定义各类嵌入的参数映射表
    embedding_param_map = {
        # 文档文本嵌入
        document_text_embedding: {
            "data": documents.loc[:, ["id", "text"]] if documents is not None else None,
            "embed_column": "text",
        },
        # 关系描述嵌入
        relationship_description_embedding: {
            "data": relationships.loc[:, ["id", "description"]]
            if relationships is not None
            else None,
            "embed_column": "description",
        },
        # 文本单元嵌入
        text_unit_text_embedding: {
            "data": text_units.loc[:, ["id", "text"]]
            if text_units is not None
            else None,
            "embed_column": "text",
        },
        # 实体标题嵌入
        entity_title_embedding: {
            "data": entities.loc[:, ["id", "title"]] if entities is not None else None,
            "embed_column": "title",
        },
        # 实体描述嵌入(标题+描述组合)
        entity_description_embedding: {
            "data": entities.loc[:, ["id", "title", "description"]].assign(
                title_description=lambda df: df["title"] + ":" + df["description"]
            )
            if entities is not None
            else None,
            "embed_column": "title_description",
        },
        # 社区标题嵌入
        community_title_embedding: {
            "data": community_reports.loc[:, ["id", "title"]]
            if community_reports is not None
            else None,
            "embed_column": "title",
        },
        # 社区摘要嵌入
        community_summary_embedding: {
            "data": community_reports.loc[:, ["id", "summary"]]
            if community_reports is not None
            else None,
            "embed_column": "summary",
        },
        # 社区完整内容嵌入
        community_full_content_embedding: {
            "data": community_reports.loc[:, ["id", "full_content"]]
            if community_reports is not None
            else None,
            "embed_column": "full_content",
        },
    }

    logger.info("开始创建文本嵌入")
    
    # 统计需要处理的字段数量，设置工作流级别的进度跟踪
    actual_fields = [field for field in embedded_fields if embedding_param_map[field]["data"] is not None]
    if context and hasattr(context, 'business_logger') and context.business_logger:
        # 改进的估算算法：基于数据量和批处理配置
        total_rows = sum(len(embedding_param_map[field]["data"]) 
                        for field in actual_fields)
        # 获取批处理配置，默认值基于常见配置
        batch_size = text_embed_config.get("batch_size", 16)
        # 考虑文本分割，每行平均可能产生2-4个分片
        estimated_snippets = total_rows * 3
        # 根据批处理大小估算调用次数
        estimated_total_calls = max(1, (estimated_snippets + batch_size - 1) // batch_size)
        context.business_logger.set_llm_progress(
            total_count=estimated_total_calls,
            operation_name="文本嵌入"
        )
    
    outputs = {}
    # 遍历所有需要生成嵌入的字段
    for field in embedded_fields:
        if embedding_param_map[field]["data"] is None:
            msg = f"嵌入字段 {field} 已指定但数据表不在存储中. 这可能是有意的 - 如果您期望它在这里,请检查日志中的早期错误."
            logger.warning(msg)
        else:
            # 为该字段生成嵌入向量
            outputs[field] = await _run_embeddings(
                name=field,
                callbacks=callbacks,
                cache=cache,
                text_embed_config=text_embed_config,
                **embedding_param_map[field],
            )
    
    # 完成工作流级别的进度跟踪
    if context and hasattr(context, 'business_logger') and context.business_logger:
        context.business_logger.clear_llm_progress()
        
    return outputs


async def _run_embeddings(
    name: str,
    data: pd.DataFrame,
    embed_column: str,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    text_embed_config: dict,
) -> pd.DataFrame:
    """
    为单个字段生成文本嵌入.
    
    该函数调用文本嵌入生成器为指定字段的文本内容生成向量嵌入,
    并处理可能出现的异常情况,确保流程的稳定性.
    
    参数:
        name (str): 嵌入字段名称.
        data (pd.DataFrame): 包含文本数据的DataFrame.
        embed_column (str): 需要嵌入的列名.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        cache (PipelineCache): 流水线缓存对象.
        text_embed_config (dict): 文本嵌入配置字典.
    
    返回:
        pd.DataFrame: 包含ID和嵌入向量的DataFrame.
    """
    try:
        # 调用文本嵌入生成器（进度跟踪已在工作流级别统一管理）
        embeddings = await embed_text(
            input=data,
            callbacks=callbacks,
            cache=cache,
            embed_column=embed_column,
            embedding_name=name,
            strategy=text_embed_config["strategy"],
        )
        data["embedding"] = embeddings
    except Exception as e:
        # 处理嵌入生成异常,使用空值填充
        logger.warning(f"[跳过异常] 文本嵌入生成失败 name={name}: {e}")
        data["embedding"] = [None] * len(data)
    return data.loc[:, ["id", "embedding"]]
