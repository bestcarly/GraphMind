"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建社区的工作流实现,负责基于实体关系图进行聚类分析,发现社区结构,并为每个社区生成详细信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from datetime import datetime, timezone
from typing import cast
from uuid import uuid4

import numpy as np
import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.data_model.schemas import COMMUNITIES_FINAL_COLUMNS
from azathoth.index.operations.cluster_graph import cluster_graph
from azathoth.index.operations.create_graph import create_graph
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    转换最终社区的所有步骤.
    
    该工作流负责:
    1. 从存储中加载实体和关系数据;
    2. 基于配置参数进行图聚类,发现社区结构;
    3. 生成社区详细信息并保存到存储.
    
    参数:
        config (GraphRagConfig): 图形RAG配置对象,包含聚类相关配置.
        context (PipelineRunContext): 流水线运行上下文,包含存储、回调等.
    
    返回:
        WorkflowFunctionOutput: 包含社区数据的工作流输出.
    """
    entities = await load_table_from_storage("entities", context.storage)
    relationships = await load_table_from_storage("relationships", context.storage)

    max_cluster_size = config.cluster_graph.max_cluster_size
    use_lcc = config.cluster_graph.use_lcc
    seed = config.cluster_graph.seed

    output = create_communities(
        entities,
        relationships,
        max_cluster_size=max_cluster_size,
        use_lcc=use_lcc,
        seed=seed,
    )

    await write_table_to_storage(output, "communities", context.storage)

    return WorkflowFunctionOutput(result=output)


def create_communities(
    entities: pd.DataFrame,
    relationships: pd.DataFrame,
    max_cluster_size: int,
    use_lcc: bool,
    seed: int | None = None,
) -> pd.DataFrame:
    """
    创建社区的核心处理函数.
    
    该函数执行以下步骤:
    1. 基于关系数据创建图结构;
    2. 使用聚类算法对图进行分层聚类;
    3. 为每个社区聚合实体ID、关系ID和文本单元ID;
    4. 构建社区层次结构,包含父子关系;
    5. 添加元数据信息,如创建时间、大小等;
    6. 返回最终的社区数据框.
    
    参数:
        entities (pd.DataFrame): 实体数据框,包含实体的基本信息.
        relationships (pd.DataFrame): 关系数据框,包含实体间的关系信息.
        max_cluster_size (int): 单个聚类的最大大小.
        use_lcc (bool): 是否仅使用最大连通分量进行聚类.
        seed (int | None): 随机种子,用于保证聚类结果的可重现性.
    
    返回:
        pd.DataFrame: 包含社区详细信息的数据框,包含层级、实体、关系等信息.
    """
    # 基于关系创建图结构
    graph = create_graph(relationships, edge_attr=["weight"])

    # 执行图聚类,发现社区结构
    clusters = cluster_graph(
        graph,
        max_cluster_size,
        use_lcc,
        seed=seed,
    )

    # 创建社区基础数据框
    communities = pd.DataFrame(
        clusters, columns=pd.Index(["level", "community", "parent", "title"])
    ).explode("title")
    communities["community"] = communities["community"].astype(int)

    # 为每个社区聚合实体ID
    entity_ids = communities.merge(entities, on="title", how="inner")
    entity_ids = (
        entity_ids.groupby("community").agg(entity_ids=("id", list)).reset_index()
    )

    # 为每个社区聚合关系ID
    # 仅限于源和目标都在同一社区内的关系
    max_level = communities["level"].max()
    all_grouped = pd.DataFrame(
        columns=["community", "level", "relationship_ids", "text_unit_ids"]  # type: ignore
    )
    
    # 遍历每个层级,聚合关系和文本单元ID
    for level in range(max_level + 1):
        communities_at_level = communities.loc[communities["level"] == level]
        
        # 匹配关系的源节点到社区
        sources = relationships.merge(
            communities_at_level, left_on="source", right_on="title", how="inner"
        )
        
        # 匹配关系的目标节点到社区
        targets = sources.merge(
            communities_at_level, left_on="target", right_on="title", how="inner"
        )
        
        # 仅保留源和目标在同一社区的关系
        matched = targets.loc[targets["community_x"] == targets["community_y"]]
        text_units = matched.explode("text_unit_ids")
        
        # 按社区分组聚合关系ID和文本单元ID
        grouped = (
            text_units.groupby(["community_x", "level_x", "parent_x"])
            .agg(relationship_ids=("id", list), text_unit_ids=("text_unit_ids", list))
            .reset_index()
        )
        grouped.rename(
            columns={
                "community_x": "community",
                "level_x": "level",
                "parent_x": "parent",
            },
            inplace=True,
        )
        all_grouped = pd.concat([
            all_grouped,
            grouped.loc[
                :, ["community", "level", "parent", "relationship_ids", "text_unit_ids"]
            ],
        ])

    # 去重ID列表
    all_grouped["relationship_ids"] = all_grouped["relationship_ids"].apply(
        lambda x: sorted(set(x))
    )
    all_grouped["text_unit_ids"] = all_grouped["text_unit_ids"].apply(
        lambda x: sorted(set(x))
    )

    # 合并所有数据并添加新字段
    final_communities = all_grouped.merge(entity_ids, on="community", how="inner")
    
    # 生成唯一ID和人类可读ID
    final_communities["id"] = [str(uuid4()) for _ in range(len(final_communities))]
    final_communities["human_readable_id"] = final_communities["community"]
    final_communities["title"] = "Community " + final_communities["community"].astype(
        str
    )
    final_communities["parent"] = final_communities["parent"].astype(int)
    
    # 构建社区父子关系,创建双向树结构
    parent_grouped = cast(
        "pd.DataFrame",
        final_communities.groupby("parent").agg(children=("community", "unique")),
    )
    final_communities = final_communities.merge(
        parent_grouped,
        left_on="community",
        right_on="parent",
        how="left",
    )
    
    # 将NaN的children替换为空列表
    final_communities["children"] = final_communities["children"].apply(
        lambda x: x if isinstance(x, np.ndarray) else []  # type: ignore
    )
    
    # 添加增量更新跟踪字段
    final_communities["period"] = datetime.now(timezone.utc).date().isoformat()
    final_communities["size"] = final_communities.loc[:, "entity_ids"].apply(len)

    # 返回最终的社区数据框,仅包含指定列
    return final_communities.loc[
        :,
        COMMUNITIES_FINAL_COLUMNS,
    ]
