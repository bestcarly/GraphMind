"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义Pipeline管道类型, 用于组织与顺序执行工作流.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from collections.abc import Generator

from azathoth.index.typing.workflow import Workflow


class Pipeline:
    """
    管道类, 封装工作流的运行.

    提供以下能力:
    1. 管理工作流列表;
    2. 顺序运行工作流并生成迭代器;
    3. 提供工作流名称列表访问.
    """

    def __init__(self, workflows: list[Workflow]):
        """
        初始化Pipeline.

        参数:
            workflows (list[Workflow]): 工作流列表, 按顺序执行.
        """
        self.workflows = workflows

    def run(self) -> Generator[Workflow]:
        """
        按顺序运行管道中的工作流.

        返回:
            Generator[Workflow]: 对管道工作流的生成器.
        """
        yield from self.workflows

    def names(self) -> list[str]:
        """
        返回管道中工作流的名称列表.

        返回:
            list[str]: 工作流名称列表.
        """
        return [name for name, _ in self.workflows]
