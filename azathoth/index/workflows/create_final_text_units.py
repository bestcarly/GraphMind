
"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建最终文本单元工作流,通过聚合实体、关系和协变量信息生成完整的文本单元表,建立文本单元与知识图谱元素的关联关系.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.data_model.schemas import TEXT_UNITS_FINAL_COLUMNS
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
    执行创建最终文本单元的工作流.
    
    该函数加载文本单元、实体、关系和协变量数据,通过关联和聚合操作生成包含完整信息的最终文本单元表.
    最终文本单元包含与其相关的所有实体ID、关系ID和协变量ID列表.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含最终文本单元DataFrame的工作流输出.
    """
    # 加载基础文本单元数据
    text_units = await load_table_from_storage("text_units", context.storage)
    # 加载最终实体数据
    final_entities = await load_table_from_storage("entities", context.storage)
    # 加载最终关系数据
    final_relationships = await load_table_from_storage(
        "relationships", context.storage
    )
    # 加载协变量数据 如果启用声明提取功能
    final_covariates = None
    if config.extract_claims.enabled and await storage_has_table(
        "covariates", context.storage
    ):
        final_covariates = await load_table_from_storage("covariates", context.storage)

    # 创建最终文本单元,聚合所有相关信息
    output = create_final_text_units(
        text_units,
        final_entities,
        final_relationships,
        final_covariates,
    )

    # 将结果写入存储
    await write_table_to_storage(output, "text_units", context.storage)

    return WorkflowFunctionOutput(result=output)


def create_final_text_units(
    text_units: pd.DataFrame,
    final_entities: pd.DataFrame,
    final_relationships: pd.DataFrame,
    final_covariates: pd.DataFrame | None,
) -> pd.DataFrame:
    """
    创建最终文本单元表,聚合实体、关系和协变量信息.
    
    该函数将文本单元与相关的实体、关系和协变量进行关联,生成包含完整引用信息的最终文本单元表.
    每个文本单元将包含其涉及的所有实体ID、关系ID和协变量ID列表.
    
    参数:
        text_units (pd.DataFrame): 基础文本单元数据.
        final_entities (pd.DataFrame): 最终实体数据表.
        final_relationships (pd.DataFrame): 最终关系数据表.
        final_covariates (pd.DataFrame | None): 协变量数据表,可选.
    
    返回:
        pd.DataFrame: 包含聚合信息的最终文本单元表.
    """
    # 选择文本单元的基础字段
    selected = text_units.loc[:, ["id", "text", "document_ids", "n_tokens"]]
    # 添加人类可读ID
    selected["human_readable_id"] = selected.index + 1

    # 处理实体关联
    entity_join = _entities(final_entities)
    # 处理关系关联
    relationship_join = _relationships(final_relationships)

    # 执行实体关联合并
    entity_joined = _join(selected, entity_join)
    # 执行关系关联合并
    relationship_joined = _join(entity_joined, relationship_join)
    final_joined = relationship_joined

    # 处理协变量关联 如果存在
    if final_covariates is not None:
        covariate_join = _covariates(final_covariates)
        final_joined = _join(relationship_joined, covariate_join)
    else:
        # 如果没有协变量数据,设置空列表
        final_joined["covariate_ids"] = [[] for i in range(len(final_joined))]

    # 按ID分组并聚合,处理可能的重复数据
    aggregated = final_joined.groupby("id", sort=False).agg("first").reset_index()

    # 返回符合最终列规范的数据
    return aggregated.loc[
        :,
        TEXT_UNITS_FINAL_COLUMNS,
    ]


def _entities(df: pd.DataFrame) -> pd.DataFrame:
    """
    处理实体数据,生成文本单元到实体ID的映射表.
    
    参数:
        df (pd.DataFrame): 包含实体ID和文本单元ID的数据表.
    
    返回:
        pd.DataFrame: 以文本单元ID为键,实体ID列表为值的映射表.
    """
    # 选择实体ID和文本单元ID字段
    selected = df.loc[:, ["id", "text_unit_ids"]]
    # 展开文本单元ID列表,每行一个文本单元ID
    unrolled = selected.explode(["text_unit_ids"]).reset_index(drop=True)

    # 按文本单元ID分组,聚合实体ID列表
    return (
        unrolled.groupby("text_unit_ids", sort=False)
        .agg(entity_ids=("id", "unique"))
        .reset_index()
        .rename(columns={"text_unit_ids": "id"})
    )


def _relationships(df: pd.DataFrame) -> pd.DataFrame:
    """
    处理关系数据,生成文本单元到关系ID的映射表.
    
    参数:
        df (pd.DataFrame): 包含关系ID和文本单元ID的数据表.
    
    返回:
        pd.DataFrame: 以文本单元ID为键,关系ID列表为值的映射表.
    """
    # 选择关系ID和文本单元ID字段
    selected = df.loc[:, ["id", "text_unit_ids"]]
    # 展开文本单元ID列表,每行一个文本单元ID
    unrolled = selected.explode(["text_unit_ids"]).reset_index(drop=True)

    # 按文本单元ID分组,聚合关系ID列表
    return (
        unrolled.groupby("text_unit_ids", sort=False)
        .agg(relationship_ids=("id", "unique"))
        .reset_index()
        .rename(columns={"text_unit_ids": "id"})
    )


def _covariates(df: pd.DataFrame) -> pd.DataFrame:
    """
    处理协变量数据,生成文本单元到协变量ID的映射表.
    
    参数:
        df (pd.DataFrame): 包含协变量ID和文本单元ID的数据表.
    
    返回:
        pd.DataFrame: 以文本单元ID为键,协变量ID列表为值的映射表.
    """
    # 选择协变量ID和文本单元ID字段
    selected = df.loc[:, ["id", "text_unit_id"]]

    # 按文本单元ID分组,聚合协变量ID列表
    return (
        selected.groupby("text_unit_id", sort=False)
        .agg(covariate_ids=("id", "unique"))
        .reset_index()
        .rename(columns={"text_unit_id": "id"})
    )


def _join(left, right):
    """
    执行左连接操作,将两个DataFrame按ID字段合并.
    
    参数:
        left: 左侧DataFrame,主表.
        right: 右侧DataFrame,关联表.
    
    返回:
        合并后的DataFrame,保留左表所有记录.
    """
    return left.merge(
        right,
        on="id",
        how="left",
        suffixes=["_1", "_2"],
    )
