


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于文本单元增量更新工作流,在增量索引过程中更新文本单元数据,处理实体ID映射和ID分配,确保增量更新的数据一致性.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

import numpy as np
import pandas as pd

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.run.utils import get_update_storages
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.storage.pipeline_storage import PipelineStorage
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage

# 获取模块日志记录器
logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行文本单元增量更新工作流.
    
    该函数在增量索引过程中更新文本单元数据,处理实体ID映射关系,
    合并新旧文本单元数据,并确保增量更新的数据一致性和ID连续性.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 更新完成的工作流输出(无结果数据).
    """
    logger.info("开始更新文本单元")
    
    # 获取增量更新相关的存储对象
    output_storage, previous_storage, delta_storage = get_update_storages(
        config, context.state["update_timestamp"]
    )
    # 获取实体ID映射关系
    entity_id_mapping = context.state["incremental_update_entity_id_mapping"]

    # 执行文本单元更新和合并
    merged_text_units = await _update_text_units(
        previous_storage, delta_storage, output_storage, entity_id_mapping
    )

    # 将合并后的文本单元保存到状态中
    context.state["incremental_update_merged_text_units"] = merged_text_units

    return WorkflowFunctionOutput(result=None)


async def _update_text_units(
    previous_storage: PipelineStorage,
    delta_storage: PipelineStorage,
    output_storage: PipelineStorage,
    entity_id_mapping: dict,
) -> pd.DataFrame:
    """
    更新文本单元输出数据.
    
    该函数从不同的存储中加载新旧文本单元数据,进行合并和更新处理,
    并将结果写入输出存储,确保增量更新的数据完整性.
    
    参数:
        previous_storage (PipelineStorage): 包含旧数据的存储对象.
        delta_storage (PipelineStorage): 包含增量数据的存储对象.
        output_storage (PipelineStorage): 输出存储对象.
        entity_id_mapping (dict): 实体ID映射字典.
    
    返回:
        pd.DataFrame: 合并后的文本单元数据表.
    """
    # 从不同存储中加载文本单元数据
    old_text_units = await load_table_from_storage("text_units", previous_storage)
    delta_text_units = await load_table_from_storage("text_units", delta_storage)
    
    # 执行文本单元的更新和合并处理
    merged_text_units = _update_and_merge_text_units(
        old_text_units, delta_text_units, entity_id_mapping
    )

    # 将合并后的数据写入输出存储
    await write_table_to_storage(merged_text_units, "text_units", output_storage)

    return merged_text_units


def _update_and_merge_text_units(
    old_text_units: pd.DataFrame,
    delta_text_units: pd.DataFrame,
    entity_id_mapping: dict,
) -> pd.DataFrame:
    """
    更新和合并文本单元数据.
    
    该函数处理增量更新中的文本单元合并,包括实体ID映射更新、人类可读ID分配,
    以及新旧数据的合并,确保增量更新的数据一致性和ID连续性.
    
    参数:
        old_text_units (pd.DataFrame): 旧的文本单元数据表.
        delta_text_units (pd.DataFrame): 增量文本单元数据表.
        entity_id_mapping (dict): 实体ID映射字典,用于更新实体引用.
    
    返回:
        pd.DataFrame: 更新后的文本单元数据表.
    """
    # 根据实体ID映射更新增量文本单元中的实体引用
    if entity_id_mapping:
        delta_text_units["entity_ids"] = delta_text_units["entity_ids"].apply(
            lambda x: [entity_id_mapping.get(i, i) for i in x] if x is not None else x
        )

    # 为增量文本单元分配连续的人类可读ID
    initial_id = old_text_units["human_readable_id"].max() + 1
    delta_text_units["human_readable_id"] = np.arange(
        initial_id, initial_id + len(delta_text_units)
    )
    
    # 合并新旧文本单元数据
    return pd.concat([old_text_units, delta_text_units], ignore_index=True, copy=False)
