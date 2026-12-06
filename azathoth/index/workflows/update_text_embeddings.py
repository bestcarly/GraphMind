


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于文本嵌入增量更新工作流,在增量索引过程中为新增的文本内容生成向量嵌入,支持增量数据的语义检索功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

from azathoth.config.get_embedding_settings import get_embedding_settings
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.run.utils import get_update_storages
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.index.workflows.generate_text_embeddings import generate_text_embeddings
from azathoth.utils.storage import write_table_to_storage

# 获取模块日志记录器
logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行文本嵌入增量更新工作流.
    
    该函数在增量索引过程中为新增的文本内容生成向量嵌入,包括文档、实体、关系、
    文本单元和社区报告等,确保增量数据的语义检索功能正常工作.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含嵌入生成配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 更新完成的工作流输出(无结果数据).
    """
    logger.info("开始更新文本嵌入")
    
    # 获取输出存储对象 增量更新中只需要输出存储
    output_storage, _, _ = get_update_storages(
        config, context.state["update_timestamp"]
    )

    # 从状态中获取增量更新后的各类数据
    final_documents_df = context.state["incremental_update_final_documents"]
    merged_relationships_df = context.state["incremental_update_merged_relationships"]
    merged_text_units = context.state["incremental_update_merged_text_units"]
    merged_entities_df = context.state["incremental_update_merged_entities"]
    merged_community_reports = context.state[
        "incremental_update_merged_community_reports"
    ]

    # 获取嵌入配置和字段列表
    embedded_fields = config.embed_text.names
    text_embed = get_embedding_settings(config)
    
    # 为增量更新后的数据生成文本嵌入
    result = await generate_text_embeddings(
        documents=final_documents_df,
        relationships=merged_relationships_df,
        text_units=merged_text_units,
        entities=merged_entities_df,
        community_reports=merged_community_reports,
        callbacks=context.callbacks,
        cache=context.cache,
        text_embed_config=text_embed,
        embedded_fields=embedded_fields,
    )
    
    # 如果启用嵌入快照,保存生成的嵌入数据
    if config.snapshots.embeddings:
        for name, table in result.items():
            await write_table_to_storage(
                table,
                f"embeddings.{name}",
                output_storage,
            )

    return WorkflowFunctionOutput(result=None)
