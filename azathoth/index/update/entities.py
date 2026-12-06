"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于增量索引中的实体相关操作, 提供实体分组、合并与冲突解决工具.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import itertools

import numpy as np
import pandas as pd

from azathoth.data_model.schemas import ENTITIES_FINAL_COLUMNS


def _group_and_resolve_entities(
    old_entities_df: pd.DataFrame, delta_entities_df: pd.DataFrame
) -> tuple[pd.DataFrame, dict]:
    """
    分组并解析实体以生成去重且一致的实体表.

    该函数将已有实体与增量实体进行合并并解决冲突:
    1. 基于 title 进行对齐, 构建从增量实体到已有实体的 id 映射;
    2. 为增量实体分配连续的 human_readable_id;
    3. 合并两份数据并按 title 分组, 汇总字段并拼接描述与关联 text_unit_ids;
    4. 重新计算 frequency 字段并按最终列顺序输出.

    参数:
        old_entities_df (pd.DataFrame): 既有实体表.
        delta_entities_df (pd.DataFrame): 增量实体表.

    返回:
        tuple[pd.DataFrame, dict]: 解析后的实体表与 id 映射, 形如 (resolved_df, {df_b.id: df_a.id}).

    注意:
        - 为减少拷贝, 在可行处使用 copy=False 以优化性能;
        - degree 字段当前按 first 聚合, 如需精确可在全图上重算.
    """
    # 如果A和B中存在相同的title, 构建 {B.id : A.id} 的映射
    merged = delta_entities_df[["id", "title"]].merge(
        old_entities_df[["id", "title"]],
        on="title",
        suffixes=("_B", "_A"),
        copy=False,
    )
    id_mapping = dict(zip(merged["id_B"], merged["id_A"], strict=True))

    # 以A中的最大human_readable_id为起点, 为B分配连续ID
    initial_id = old_entities_df["human_readable_id"].max() + 1
    delta_entities_df["human_readable_id"] = np.arange(
        initial_id, initial_id + len(delta_entities_df)
    )
    # 合并A与B
    combined = pd.concat(
        [old_entities_df, delta_entities_df], ignore_index=True, copy=False
    )

    # 按title分组并解决冲突
    aggregated = (
        combined.groupby("title")
        .agg({
            "id": "first",
            "type": "first",
            "human_readable_id": "first",
            "description": lambda x: list(x.astype(str)),  # 确保转换为字符串
            # 将nd.array拼接为单个列表
            "text_unit_ids": lambda x: list(itertools.chain(*x.tolist())),
            "degree": "first",  # 可在完整新图上重新计算degree以获得更准确结果
            "x": "first",
            "y": "first",
        })
        .reset_index()
    )

    # 重新计算frequency以包含新增text_unit
    aggregated["frequency"] = aggregated["text_unit_ids"].apply(len)

    # 强制转换为DataFrame
    resolved: pd.DataFrame = pd.DataFrame(aggregated)

    # 调整列顺序以保持一致性
    resolved = resolved.loc[:, ENTITIES_FINAL_COLUMNS]

    return resolved, id_mapping
