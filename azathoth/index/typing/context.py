"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了流水线运行上下文模型,封装了流水线执行过程中所需的各种资源和状态信息,为工作流提供统一的运行环境.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

# isort: skip_file

from dataclasses import dataclass
from typing import TYPE_CHECKING

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.index.typing.state import PipelineState
from azathoth.index.typing.stats import PipelineRunStats
from azathoth.storage.pipeline_storage import PipelineStorage

if TYPE_CHECKING:
    from azathoth.core.logging.business_logger import BusinessLogger


@dataclass
class PipelineRunContext:
    """
    流水线运行上下文数据类,为当前流水线运行提供完整的执行环境.
    
    该上下文封装了流水线执行所需的所有核心组件:
    1. 统计信息收集和管理;
    2. 长期存储服务,用于持久化中间结果和最终输出;
    3. 缓存服务,用于存储和复用LLM响应;
    4. 回调机制,用于进度报告、日志记录和事件通知;
    5. 运行时状态管理,支持实验性功能和预计算结果;
    6. 业务日志记录器,用于LLM调用进度跟踪和业务流程记录.
    """

    stats: PipelineRunStats
    """流水线运行统计信息,包含执行时间、处理数量、性能指标等运行时统计数据."""
    
    storage: PipelineStorage
    """长期存储实例,流水线各阶段使用此存储持久化数据,写入的内容将保存到配置的存储提供程序."""
    
    cache: PipelineCache
    """缓存实例,用于读取之前的LLM响应结果,避免重复调用提升性能."""
    
    callbacks: WorkflowCallbacks
    """工作流回调实例,在流水线运行期间调用,用于进度更新、日志记录和状态通知."""
    
    state: PipelineState
    """运行时状态字典,用于存储任意属性、持久化预计算结果或实验性功能的临时数据."""
    
    business_logger: "BusinessLogger | None" = None
    """业务日志记录器实例,用于LLM调用进度跟踪和详细的业务流程记录."""
