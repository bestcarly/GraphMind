"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于增量索引的数据表操作, 提供社区与社区报告的合并与更新工具函数.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import pandas as pd

from azathoth.data_model.schemas import (
    COMMUNITIES_FINAL_COLUMNS,
    COMMUNITY_REPORTS_FINAL_COLUMNS,
)


def _update_and_merge_communities(
    old_communities: pd.DataFrame,
    delta_communities: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """
    更新并合并社区数据.

    该函数对既有社区与增量社区进行字段补齐、ID重映射与最终合并:
    1. 补齐缺失的 size 与 period 列;
    2. 基于旧社区最大 community 值生成增量映射表;
    3. 将增量数据中的 community 与 parent 映射到新ID;
    4. 合并两份数据, 生成统一的列与人类可读ID.

    参数:
        old_communities (pd.DataFrame): 既有社区数据表.
        delta_communities (pd.DataFrame): 增量社区数据表.

    返回:
        tuple[pd.DataFrame, dict]: 合并后的社区表与社区ID映射字典.
    """
    # 检查旧社区是否包含 size 与 period 列, 如无则补齐
    if "size" not in old_communities.columns:
        old_communities["size"] = None
    if "period" not in old_communities.columns:
        old_communities["period"] = None

    # 对增量社区执行相同的补齐
    if "size" not in delta_communities.columns:
        delta_communities["size"] = None
    if "period" not in delta_communities.columns:
        delta_communities["period"] = None

    # 以旧社区的最大 community 值为基准, 为增量社区递增分配ID
    old_max_community_id = old_communities["community"].fillna(0).astype(int).max()
    # 仅对增量社区中非NaN的 community 值进行映射
    community_id_mapping = {
        v: v + old_max_community_id + 1
        for k, v in delta_communities["community"].dropna().astype(int).items()
    }
    community_id_mapping.update({-1: -1})

    # 将 community 与 parent 列中的ID替换为映射后的新ID
    delta_communities["community"] = (
        delta_communities["community"]
        .astype(int)
        .apply(lambda x: community_id_mapping.get(x, x))
    )

    delta_communities["parent"] = (
        delta_communities["parent"]
        .astype(int)
        .apply(lambda x: community_id_mapping.get(x, x))
    )

    old_communities["community"] = old_communities["community"].astype(int)

    # 合并最终社区数据
    merged_communities = pd.concat(
        [old_communities, delta_communities], ignore_index=True, copy=False
    )

    # 生成社区标题
    merged_communities["title"] = "Community " + merged_communities["community"].astype(
        str
    )
    # 重新分配人类可读ID
    merged_communities["human_readable_id"] = merged_communities["community"]

    merged_communities = merged_communities.loc[
        :,
        COMMUNITIES_FINAL_COLUMNS,
    ]
    return merged_communities, community_id_mapping


def _update_and_merge_community_reports(
    old_community_reports: pd.DataFrame,
    delta_community_reports: pd.DataFrame,
    community_id_mapping: dict,
) -> pd.DataFrame:
    """
    更新并合并社区报告数据.

    该函数对既有与增量社区报告进行字段补齐、ID映射与最终合并:
    1. 补齐 size 与 period 列;
    2. 将 community 与 parent 映射至统一的社区ID;
    3. 合并两份数据并保持列类型兼容;
    4. 输出规范列集.

    参数:
        old_community_reports (pd.DataFrame): 既有社区报告数据表.
        delta_community_reports (pd.DataFrame): 增量社区报告数据表.
        community_id_mapping (dict): 社区ID映射字典.

    返回:
        pd.DataFrame: 合并后的社区报告数据表.
    """
    # 检查旧社区报告是否包含 size 与 period 列, 如无则补齐
    if "size" not in old_community_reports.columns:
        old_community_reports["size"] = None
    if "period" not in old_community_reports.columns:
        old_community_reports["period"] = None

    # 对增量社区报告执行相同的补齐
    if "size" not in delta_community_reports.columns:
        delta_community_reports["size"] = None
    if "period" not in delta_community_reports.columns:
        delta_community_reports["period"] = None

    # 将 community 列映射到统一ID
    delta_community_reports["community"] = (
        delta_community_reports["community"]
        .astype(int)
        .apply(lambda x: community_id_mapping.get(x, x))
    )

    # 将 parent 列映射到统一ID
    delta_community_reports["parent"] = (
        delta_community_reports["parent"]
        .astype(int)
        .apply(lambda x: community_id_mapping.get(x, x))
    )

    old_community_reports["community"] = old_community_reports["community"].astype(int)

    # 合并最终社区报告数据
    merged_community_reports = pd.concat(
        [old_community_reports, delta_community_reports], ignore_index=True, copy=False
    )

    # 使 community 列与查询侧类型保持兼容
    merged_community_reports["community"] = merged_community_reports[
        "community"
    ].astype(int)
    # 重新分配人类可读ID
    merged_community_reports["human_readable_id"] = merged_community_reports[
        "community"
    ]

    return merged_community_reports.loc[:, COMMUNITY_REPORTS_FINAL_COLUMNS]
