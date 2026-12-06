"""
Copyright (c) 2025 yanguangshun. All rights reserved.

知识图谱可视化包，提供专业的图谱图片生成功能。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

# 向后兼容导入 - 保持原有接口不变
from .generators import (
    KnowledgeGraphGenerator,
    CommunityGraphGenerator, 
    CommunityTreeGenerator
)
from .renderers import (
    GraphRenderer as D3GraphRenderer,
    TreeRenderer as D3TreeRenderer
)
from .utils import GraphDataProcessor

# 保持原有的导入方式，确保向后兼容
__all__ = [
    "KnowledgeGraphGenerator",
    "CommunityGraphGenerator",
    "CommunityTreeGenerator",
    "D3GraphRenderer", 
    "D3TreeRenderer",
    "GraphDataProcessor"
]

__version__ = "2.0.0"  # 升级版本号
