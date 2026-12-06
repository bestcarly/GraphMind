"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了进度报告相关的类型和工具类,用于跟踪和报告任务执行进度.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""


from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")


@dataclass
class Progress:
    """
    表示任务进度的数据类.
    
    该类用于封装任务执行过程中的进度信息,包括完成百分比、描述文本、
    总项目数和已完成项目数等关键信息.
    
    Attributes :
        percent: 进度百分比,范围0-1,None表示未设置
        description: 进度描述文本,用于说明当前执行的操作
        total_items: 总项目数,用于计算进度百分比
        completed_items: 已完成项目数,与total_items配合计算进度
    """

    percent: float | None = None
    """0 - 1 进度百分比"""

    description: str | None = None
    """进度描述文本"""

    total_items: int | None = None
    """总项目数"""

    completed_items: int | None = None
    """已完成项目数"""


ProgressHandler = Callable[[Progress], None]
"""
进度处理器类型定义,用于处理进度报告.

这是一个可调用对象类型,用于处理进度报告。当任务进度发生变化时,
系统会调用此类型的函数来更新进度显示或执行其他进度相关的操作.
"""


class ProgressTicker:
    """
    进度计数器类,用于增量式地发出进度报告.
    
    该类维护一个内部计数器,当调用时自动增加完成数量并触发进度回调。
    主要用于循环或迭代过程中,每次处理完一个项目后调用一次来更新进度.
    
    Attributes :
        _callback: 进度回调函数,当进度更新时被调用
        _num_total: 总项目数
        _num_complete: 已完成项目数
    """

    _callback: ProgressHandler | None
    _num_total: int
    _num_complete: int

    def __init__(self, callback: ProgressHandler | None, num_total: int):
        """
        初始化进度计数器.
        
        Args:
            callback: 进度回调函数,可以为None表示不处理进度更新
            num_total: 总项目数,用于计算进度百分比
        """
        self._callback = callback
        self._num_total = num_total
        self._num_complete = 0

    def __call__(self, num_ticks: int = 1) -> None:
        """
        发出进度更新信号.
        
        增加已完成项目数并触发进度回调函数。通常在每个项目处理完成后调用.
        
        Args:
            num_ticks: 本次完成的项目数量,默认为1
        """
        self._num_complete += num_ticks
        if self._callback is not None:
            self._callback(
                Progress(
                    total_items=self._num_total, completed_items=self._num_complete
                )
            )

    def done(self) -> None:
        """
        标记进度为完成状态.
        
        将已完成项目数设置为总项目数,表示任务已完成,并触发最终进度回调.
        """
        if self._callback is not None:
            self._callback(
                Progress(total_items=self._num_total, completed_items=self._num_total)
            )


def progress_ticker(callback: ProgressHandler | None, num_total: int) -> ProgressTicker:
    """
    创建进度计数器的工厂函数.
    
    这是一个便捷函数,用于创建ProgressTicker实例.
    
    Args:
        callback: 进度回调函数
        num_total: 总项目数
        
    Returns :
        ProgressTicker: 新创建的进度计数器实例
    """
    return ProgressTicker(callback, num_total)


def progress_iterable(
    iterable: Iterable[T],
    progress: ProgressHandler | None,
    num_total: int | None = None,
) -> Iterable[T]:
    """
    为可迭代对象包装进度处理器.
    
    该函数将进度处理逻辑集成到可迭代对象中。每当迭代器产生一个项目时,
    会自动调用进度处理器来更新进度状态.
    
    Args:
        iterable: 要包装的可迭代对象
        progress: 进度处理器函数,None表示不处理进度
        num_total: 总项目数,如果为None则尝试从iterable获取长度
        
    Yields :
        T: 原始可迭代对象中的每个项目
        
    Note:
        如果num_total为None且iterable不支持len()操作,可能会影响进度计算的准确性
    """
    if num_total is None:
        num_total = len(list(iterable))

    tick = ProgressTicker(progress, num_total)

    for item in iterable:
        tick(1)
        yield item
