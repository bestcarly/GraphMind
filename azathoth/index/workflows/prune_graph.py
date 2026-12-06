


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于图剪枝工作流,基于图统计信息对知识图谱进行智能剪枝,移除低质量节点和边,提高图的质量和可读性.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.config.models.prune_graph_config import PruneGraphConfig
from azathoth.index.operations.create_graph import create_graph
from azathoth.index.operations.graph_to_dataframes import graph_to_dataframes
from azathoth.index.operations.prune_graph import prune_graph as prune_graph_operation
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行图剪枝工作流.
    
    该函数基于图统计信息对知识图谱进行智能剪枝,移除低质量、低频率的节点和边,
    保留重要的核心结构,提高图的质量、可读性和分析效果.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含图剪枝配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含剪枝后的实体和关系DataFrame的工作流输出.
    """
    # 加载实体和关系数据
    entities = await load_table_from_storage("entities", context.storage)
    relationships = await load_table_from_storage("relationships", context.storage)

    # 执行图剪枝处理
    pruned_entities, pruned_relationships = prune_graph(
        entities,
        relationships,
        pruning_config=config.prune_graph,
    )

    # 将剪枝后的数据写入存储
    await write_table_to_storage(pruned_entities, "entities", context.storage)
    await write_table_to_storage(pruned_relationships, "relationships", context.storage)

    return WorkflowFunctionOutput(
        result={
            "entities": pruned_entities,
            "relationships": pruned_relationships,
        }
    )


def prune_graph(
    entities: pd.DataFrame,
    relationships: pd.DataFrame,
    pruning_config: PruneGraphConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    基于图统计信息对完整图进行剪枝处理.
    
    该函数通过分析图的统计特征(节点频次、度数、边权重等)来识别和移除低质量元素,
    保留图的核心结构和重要连接,提高图的质量和可分析性.
    
    参数:
        entities (pd.DataFrame): 实体数据表.
        relationships (pd.DataFrame): 关系数据表.
        pruning_config (PruneGraphConfig): 图剪枝配置对象.
    
    返回:
        tuple[pd.DataFrame, pd.DataFrame]: 返回(剪枝后实体, 剪枝后关系)的元组.
    """
    # 创建临时图对象用于剪枝,然后转换回DataFrame格式
    graph = create_graph(relationships, edge_attr=["weight"], nodes=entities)
    
    # 执行图剪枝操作,应用各种统计阈值
    pruned = prune_graph_operation(
        graph,
        min_node_freq=pruning_config.min_node_freq,  # 最小节点频次
        max_node_freq_std=pruning_config.max_node_freq_std,  # 最大节点频次标准差
        min_node_degree=pruning_config.min_node_degree,  # 最小节点度数
        max_node_degree_std=pruning_config.max_node_degree_std,  # 最大节点度数标准差
        min_edge_weight_pct=pruning_config.min_edge_weight_pct,  # 最小边权重百分比
        remove_ego_nodes=pruning_config.remove_ego_nodes,  # 是否移除自我中心节点
        lcc_only=pruning_config.lcc_only,  # 是否只保留最大连通分量
    )

    # 将剪枝后的图转换回DataFrame格式
    pruned_nodes, pruned_edges = graph_to_dataframes(
        pruned, node_columns=["title"], edge_columns=["source", "target"]
    )

    # 从完整的节点和边数据中筛选出剪枝后保留的部分
    subset_entities = pruned_nodes.merge(entities, on="title", how="inner")
    subset_relationships = pruned_edges.merge(
        relationships, on=["source", "target"], how="inner"
    )

    return (subset_entities, subset_relationships)
