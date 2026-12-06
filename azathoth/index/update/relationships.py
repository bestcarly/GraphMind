


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于增量索引中的关系相关操作和工具函数,提供关系数据的更新、合并和冲突解决功能,确保增量更新中关系数据的一致性和完整性.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import itertools

import numpy as np
import pandas as pd

from azathoth.data_model.schemas import RELATIONSHIPS_FINAL_COLUMNS


def _update_and_merge_relationships(
    old_relationships: pd.DataFrame, delta_relationships: pd.DataFrame
) -> pd.DataFrame:
    """
    更新和合并关系数据.
    
    该函数将旧的关系数据与增量关系数据进行智能合并,处理ID冲突、聚合重复关系、
    重新计算度数指标,确保关系图的完整性和一致性.
    
    参数:
        old_relationships (pd.DataFrame): 旧的关系数据框.
        delta_relationships (pd.DataFrame): 增量关系数据框.
    
    返回:
        pd.DataFrame: 更新后的完整关系数据框.
        
    处理流程:
        1. ID标准化和连续性保证
        2. 数据框合并
        3. 按source-target分组聚合
        4. 度数重新计算
        5. 最终格式化输出
    """
    # 确保两个数据框的ID列都是整数类型
    delta_relationships["human_readable_id"] = delta_relationships[
        "human_readable_id"
    ].astype(int)
    old_relationships["human_readable_id"] = old_relationships[
        "human_readable_id"
    ].astype(int)

    # 调整增量关系的ID,使其大于旧关系中的最大ID,确保ID连续性
    initial_id = old_relationships["human_readable_id"].max() + 1
    delta_relationships["human_readable_id"] = np.arange(
        initial_id, initial_id + len(delta_relationships)
    )

    # 合并数据框,避免不必要的复制以提高性能
    merged_relationships = pd.concat(
        [old_relationships, delta_relationships], ignore_index=True, copy=False
    )

    # 按source-target分组并解决冲突,聚合重复的关系
    aggregated = (
        merged_relationships.groupby(["source", "target"])
        .agg({
            "id": "first",  # 保留第一个ID
            "human_readable_id": "first",  # 保留第一个可读ID
            "description": lambda x: list(x.astype(str)),  # 收集所有描述
            # 将所有text_unit_ids合并为单一列表
            "text_unit_ids": lambda x: list(itertools.chain(*x.tolist())),
            "weight": "mean",  # 计算权重平均值
            "combined_degree": "sum",  # 计算组合度数总和
        })
        .reset_index()
    )

    # 确保结果为DataFrame格式
    final_relationships: pd.DataFrame = pd.DataFrame(aggregated)

    # 重新计算源节点和目标节点的度数
    final_relationships["source_degree"] = final_relationships.groupby("source")[
        "target"
    ].transform("count")
    final_relationships["target_degree"] = final_relationships.groupby("target")[
        "source"
    ].transform("count")

    # 重新计算关系的组合度数 源节点度数 + 目标节点度数
    final_relationships["combined_degree"] = (
        final_relationships["source_degree"] + final_relationships["target_degree"]
    )

    # 返回按照最终列模式排序的关系数据
    return final_relationships.loc[
        :,
        RELATIONSHIPS_FINAL_COLUMNS,
    ]
