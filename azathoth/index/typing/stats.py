"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义流程运行统计的类型模型, 用于记录流程总耗时、文档数量、输入加载时间及各工作流的统计信息.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from dataclasses import dataclass, field


@dataclass
class PipelineRunStats:
    """
    流程运行统计信息.

    该数据类用于汇总与展示流程执行期间的关键指标, 包括总体耗时、处理文档数、输入加载时间, 以及按工作流维度的细粒度指标.
    """

    total_runtime: float = field(default=0)
    """总运行时长(秒)."""

    num_documents: int = field(default=0)
    """文档数量."""

    input_load_time: float = field(default=0)
    """输入加载时间(秒)."""

    workflows: dict[str, dict[str, float]] = field(default_factory=dict)
    """工作流统计字典, 结构为 {workflow_name: {metric_name: value}}."""
