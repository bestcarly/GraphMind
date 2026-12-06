


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于图终结化工作流,对提取的实体和关系进行最终格式化处理,包括节点属性计算、图嵌入、布局分析和GraphML快照生成.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.models.embed_graph_config import EmbedGraphConfig
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.create_graph import create_graph
from azathoth.index.operations.finalize_entities import finalize_entities
from azathoth.index.operations.finalize_relationships import finalize_relationships
from azathoth.index.operations.snapshot_graphml import snapshot_graphml
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行图终结化工作流.
    
    该函数对提取的实体和关系进行最终格式化处理,包括节点属性计算、图嵌入生成、
    布局坐标计算和GraphML格式快照生成,为后续的查询和分析提供完整的图数据结构.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含图嵌入和布局配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含最终处理的实体和关系DataFrame的工作流输出.
    """
    # 加载已提取的实体和关系数据
    entities = await load_table_from_storage("entities", context.storage)
    relationships = await load_table_from_storage("relationships", context.storage)

    # 执行图终结化处理,计算最终的实体和关系属性
    final_entities, final_relationships = finalize_graph(
        entities,
        relationships,
        callbacks=context.callbacks,
        embed_config=config.embed_graph,
        layout_enabled=config.umap.enabled,
    )

    # 将终结化后的数据写入存储
    await write_table_to_storage(final_entities, "entities", context.storage)
    await write_table_to_storage(final_relationships, "relationships", context.storage)

    # 如果启用GraphML快照,生成图的GraphML格式文件
    if config.snapshots.graphml:
        # 提取各层级的图结构,并添加描述等元数据，包含实体类型信息
        graph = create_graph(
            final_relationships, 
            edge_attr=["weight", "description", "id", "human_readable_id"],
            nodes=final_entities,
            node_id="title"
        )

        await snapshot_graphml(
            graph,
            name="graph",
            storage=context.storage,
        )

    return WorkflowFunctionOutput(
        result={
            "entities": entities,
            "relationships": relationships,
        }
    )


def finalize_graph(
    entities: pd.DataFrame,
    relationships: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    embed_config: EmbedGraphConfig | None = None,
    layout_enabled: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    对实体和关系进行终结化格式处理.
    
    该函数执行图数据的最终处理步骤,包括:
    1. 实体终结化: 计算节点度数、频次等属性,生成图嵌入和布局坐标
    2. 关系终结化: 标准化关系数据格式,计算边权重等属性
    
    参数:
        entities (pd.DataFrame): 提取的实体数据表.
        relationships (pd.DataFrame): 提取的关系数据表.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        embed_config (EmbedGraphConfig | None): 图嵌入配置,可选.
        layout_enabled (bool): 是否启用图布局计算,默认为False.
    
    返回:
        tuple[pd.DataFrame, pd.DataFrame]: 返回(终结化实体, 终结化关系)的元组.
    """
    # 对实体进行终结化处理,包括度数计算、嵌入生成和布局坐标
    final_entities = finalize_entities(
        entities, relationships, callbacks, embed_config, layout_enabled
    )
    # 对关系进行终结化处理,标准化数据格式
    final_relationships = finalize_relationships(relationships)
    return (final_entities, final_relationships)
