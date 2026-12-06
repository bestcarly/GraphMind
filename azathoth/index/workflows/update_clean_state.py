


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于更新状态清理工作流,在增量更新完成后清理临时状态信息,释放内存资源并保持系统状态的一致性.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput

# 获取模块日志记录器
logger = logging.getLogger(__name__)


async def run_workflow(  # noqa: RUF029
    _config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行更新状态清理工作流.
    
    该函数在增量更新完成后清理临时状态信息,删除以"incremental_update_"开头的状态键,
    释放内存资源并保持系统状态的一致性,为下一次更新做准备.
    
    参数:
        _config (GraphRagConfig): 图RAG配置对象(未使用).
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 清理完成的工作流输出(无结果数据).
    """
    logger.info("开始清理更新状态")
    
    # 识别需要删除的增量更新相关状态键
    keys_to_delete = [
        key_name
        for key_name in context.state
        if key_name.startswith("incremental_update_")
    ]

    # 逐个删除临时状态信息
    for key_name in keys_to_delete:
        del context.state[key_name]
        logger.debug(f"已删除状态键: {key_name}")

    logger.info(f"状态清理完成,共删除 {len(keys_to_delete)} 个临时状态键")
    return WorkflowFunctionOutput(result=None)
