


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于增量索引的数据框操作和工具函数,提供文档差异计算和数据框合并功能,支持增量更新中的新增、删除文档检测和数据合并处理.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from azathoth.storage.pipeline_storage import PipelineStorage
from azathoth.utils.storage import (
    load_table_from_storage,
    write_table_to_storage,
)


@dataclass
class InputDelta:
    """
    用于保存输入数据差异的数据类.
    
    该类封装了增量索引过程中计算出的文档变化情况,包括新增和删除的文档数据.
    用于在增量更新流程中传递和管理文档差异信息.
    
    属性:
        new_inputs (pd.DataFrame): 新增的输入文档数据框.
        deleted_inputs (pd.DataFrame): 已删除的输入文档数据框.
    """

    new_inputs: pd.DataFrame
    deleted_inputs: pd.DataFrame


async def get_delta_docs(
    input_dataset: pd.DataFrame, storage: PipelineStorage
) -> InputDelta:
    """
    计算输入数据集与最终文档之间的差异.
    
    该函数通过比较当前输入数据集和存储中的最终文档,识别出新增的文档和已删除的文档,
    为增量索引提供精确的变更信息.
    
    参数:
        input_dataset (pd.DataFrame): 当前的输入数据集.
        storage (PipelineStorage): 流水线存储对象,用于访问历史文档.
    
    返回:
        InputDelta: 包含新增文档和删除文档的输入差异对象.
        
    处理流程:
        1. 从存储中加载最终文档
        2. 提取文档标题进行比较
        3. 识别新增文档(在输入中但不在历史中)
        4. 识别删除文档(在历史中但不在输入中)
    """
    # 从存储中加载最终文档数据
    final_docs = await load_table_from_storage("documents", storage)

    # 从最终文档和数据集中提取唯一的文档标题
    previous_docs: list[str] = final_docs["title"].unique().tolist()
    dataset_docs: list[str] = input_dataset["title"].unique().tolist()

    # 获取新增文档 在当前输入中但不在历史文档中
    new_docs = input_dataset.loc[~input_dataset["title"].isin(previous_docs)]

    # 获取删除文档 在历史文档中但不在当前输入中
    deleted_docs = final_docs.loc[~final_docs["title"].isin(dataset_docs)]

    return InputDelta(new_docs, deleted_docs)


async def concat_dataframes(
    name: str,
    previous_storage: PipelineStorage,
    delta_storage: PipelineStorage,
    output_storage: PipelineStorage,
) -> pd.DataFrame:
    """
    连接和合并数据框.
    
    该函数将之前的数据和增量数据进行合并,确保ID的连续性和数据的完整性.
    主要用于增量索引中合并新旧数据,生成最终的完整数据集.
    
    参数:
        name (str): 数据表的名称.
        previous_storage (PipelineStorage): 之前数据的存储对象.
        delta_storage (PipelineStorage): 增量数据的存储对象.
        output_storage (PipelineStorage): 输出数据的存储对象.
    
    返回:
        pd.DataFrame: 合并后的完整数据框.
        
    处理流程:
        1. 从各个存储中加载数据
        2. 为增量数据分配连续的可读ID
        3. 合并数据框
        4. 保存到输出存储
    """
    # 从各个存储中加载数据
    old_df = await load_table_from_storage(name, previous_storage)
    delta_df = await load_table_from_storage(name, delta_storage)

    # 合并最终文档,确保ID连续性
    initial_id = old_df["human_readable_id"].max() + 1
    delta_df["human_readable_id"] = np.arange(initial_id, initial_id + len(delta_df))
    final_df = pd.concat([old_df, delta_df], ignore_index=True, copy=False)

    # 将合并后的数据保存到输出存储
    await write_table_to_storage(final_df, name, output_storage)

    return final_df
