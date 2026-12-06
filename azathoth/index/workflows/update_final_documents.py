


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于最终文档增量更新工作流,在增量索引过程中合并新旧文档数据,确保文档数据的完整性和一致性.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.run.utils import get_update_storages
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.index.update.incremental_index import concat_dataframes

# 获取模块日志记录器
logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行最终文档增量更新工作流.
    
    该函数在增量索引过程中合并新旧文档数据,使用专门的DataFrame合并函数
    处理文档数据的增量更新,确保文档数据的完整性和一致性.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 更新完成的工作流输出(无结果数据).
    """
    logger.info("开始更新文档")
    
    # 获取增量更新相关的存储对象
    output_storage, previous_storage, delta_storage = get_update_storages(
        config, context.state["update_timestamp"]
    )

    # 使用专门的DataFrame合并函数处理文档数据
    final_documents = await concat_dataframes(
        "documents", previous_storage, delta_storage, output_storage
    )

    # 将最终文档数据保存到状态中
    context.state["incremental_update_final_documents"] = final_documents

    return WorkflowFunctionOutput(result=None)
