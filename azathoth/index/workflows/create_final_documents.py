"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建最终文档的工作流实现,负责将原始文档与文本单元关联,构建包含文本块信息的最终文档结构.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.data_model.schemas import DOCUMENTS_FINAL_COLUMNS
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    _config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    转换最终文档的所有步骤.
    
    该工作流负责:
    1. 从存储中加载原始文档和文本单元数据;
    2. 将文档与其对应的文本单元进行关联;
    3. 构建包含文本块ID列表的最终文档结构;
    4. 保存最终文档到存储.
    
    参数:
        _config (GraphRagConfig): 图形RAG配置对象(此工作流中未使用).
        context (PipelineRunContext): 流水线运行上下文,包含存储、回调等.
    
    返回:
        WorkflowFunctionOutput: 包含最终文档数据的工作流输出.
    """
    documents = await load_table_from_storage("documents", context.storage)
    text_units = await load_table_from_storage("text_units", context.storage)

    output = create_final_documents(documents, text_units)

    await write_table_to_storage(output, "documents", context.storage)

    return WorkflowFunctionOutput(result=output)


def create_final_documents(
    documents: pd.DataFrame, text_units: pd.DataFrame
) -> pd.DataFrame:
    """
    创建最终文档的核心处理函数.
    
    该函数执行以下步骤:
    1. 展开文本单元的文档ID关联,建立文本块与文档的映射;
    2. 通过内连接将文本单元与原始文档合并;
    3. 按文档ID分组聚合,收集每个文档包含的文本单元ID列表;
    4. 与原始文档进行右连接,确保所有文档都被保留;
    5. 添加人类可读ID和元数据字段;
    6. 返回符合最终文档模式的数据框.
    
    参数:
        documents (pd.DataFrame): 原始文档数据框,包含文档的基本信息.
        text_units (pd.DataFrame): 文本单元数据框,包含分块后的文本信息.
    
    返回:
        pd.DataFrame: 最终文档数据框,包含文档信息和关联的文本单元ID列表.
    """
    # 展开文本单元的文档ID关联,重命名列以便后续合并
    exploded = (
        text_units.explode("document_ids")
        .loc[:, ["id", "document_ids", "text"]]
        .rename(
            columns={
                "document_ids": "chunk_doc_id",
                "id": "chunk_id",
                "text": "chunk_text",
            }
        )
    )

    # 通过文档ID将文本单元与原始文档合并
    joined = exploded.merge(
        documents,
        left_on="chunk_doc_id",
        right_on="id",
        how="inner",
        copy=False,
    )

    # 按文档ID分组,聚合每个文档包含的文本单元ID列表
    docs_with_text_units = joined.groupby("id", sort=False).agg(
        text_unit_ids=("chunk_id", list)
    )

    # 与原始文档进行右连接,确保所有文档都被保留
    rejoined = docs_with_text_units.merge(
        documents,
        on="id",
        how="right",
        copy=False,
    ).reset_index(drop=True)

    # 确保ID为字符串类型,添加人类可读ID
    rejoined["id"] = rejoined["id"].astype(str)
    rejoined["human_readable_id"] = rejoined.index + 1

    # 如果没有元数据列,添加空的元数据列
    if "metadata" not in rejoined.columns:
        rejoined["metadata"] = pd.Series(dtype="object")

    # 返回符合最终文档模式的列
    return rejoined.loc[:, DOCUMENTS_FINAL_COLUMNS]
