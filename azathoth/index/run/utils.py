"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块为Azathoth索引引擎的运行工具函数集合,提供流水线上下文创建、回调链路组装、增量存储管理等基础能力,支撑主流程的高效调度与解耦.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""



from azathoth.cache.memory_pipeline_cache import InMemoryCache
from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
from azathoth.callbacks.progress_workflow_callbacks import ProgressWorkflowCallbacks
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.callbacks.workflow_callbacks_manager import WorkflowCallbacksManager
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.state import PipelineState
from azathoth.index.typing.stats import PipelineRunStats
from azathoth.logger.base import ProgressLogger
from azathoth.storage.memory_pipeline_storage import MemoryPipelineStorage
from azathoth.storage.pipeline_storage import PipelineStorage
from azathoth.utils.api import create_storage_from_config


def create_run_context(
    storage: PipelineStorage | None = None,
    cache: PipelineCache | None = None,
    callbacks: WorkflowCallbacks | None = None,
    stats: PipelineRunStats | None = None,
    state: PipelineState | None = None,
) -> PipelineRunContext:
    """
    创建流水线运行上下文.
    
    参数:
        storage (PipelineStorage | None): 流水线数据存储后端
        cache (PipelineCache | None): LLM响应缓存后端
        callbacks (WorkflowCallbacks | None): 工作流回调对象
        stats (PipelineRunStats | None): 流水线运行统计信息
        state (PipelineState | None): 运行时状态字典
    
    返回:
        PipelineRunContext: 组装好的流水线运行上下文对象
    """
    return PipelineRunContext(
        stats=stats or PipelineRunStats(),
        cache=cache or InMemoryCache(),
        storage=storage or MemoryPipelineStorage(),
        callbacks=callbacks or NoopWorkflowCallbacks(),
        state=state or {},
    )


def create_callback_chain(
    callbacks: list[WorkflowCallbacks] | None, progress: ProgressLogger | None
) -> WorkflowCallbacks:
    """
    创建包含多个回调的回调管理器.
    
    参数:
        callbacks (list[WorkflowCallbacks] | None): 需要注册的工作流回调列表
        progress (ProgressLogger | None): 进度日志回调
    
    返回:
        WorkflowCallbacks: 能分发到所有已注册回调的管理器
    """
    manager = WorkflowCallbacksManager()
    for callback in callbacks or []:
        manager.register(callback)
    if progress is not None:
        manager.register(ProgressWorkflowCallbacks(progress))
    return manager


def get_update_storages(
    config: GraphRagConfig, timestamp: str
) -> tuple[PipelineStorage, PipelineStorage, PipelineStorage]:
    """
    获取增量索引运行所需的存储对象.
    
    参数:
        config (GraphRagConfig): 流水线配置对象
        timestamp (str): 版本化存储的时间戳字符串
    
    返回:
        tuple[PipelineStorage, PipelineStorage, PipelineStorage]:
            (全量输出存储, 历史快照存储, 增量数据存储)
    """
    output_storage = create_storage_from_config(config.output)
    update_storage = create_storage_from_config(config.update_index_output)
    timestamped_storage = update_storage.child(timestamp)
    delta_storage = timestamped_storage.child("delta")
    previous_storage = timestamped_storage.child("previous")

    return output_storage, previous_storage, delta_storage
