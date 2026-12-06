"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了图聚类配置模型,提供图聚类算法的参数化设置,用于控制社区发现过程中的聚类行为和性能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pydantic import BaseModel, Field

from azathoth.config.defaults import azathoth_config_defaults


class ClusterGraphConfig(BaseModel):
    """
    图聚类配置类,用于配置图聚类算法的参数.
    
    该类定义了图聚类过程中的关键参数:
    1. 最大聚类大小,控制单个社区的规模上限;
    2. 是否使用最大连通分量,决定聚类的输入图范围;
    3. 随机种子,确保聚类结果的可重现性.
    """

    max_cluster_size: int = Field(
        description="聚类的最大大小限制,控制单个社区包含的节点数量上限,避免产生过大的社区.",
        default=azathoth_config_defaults.cluster_graph.max_cluster_size,
    )
    
    use_lcc: bool = Field(
        description="是否仅使用图的最大连通分量进行聚类,True时会忽略孤立节点和小连通分量,专注于主要的连通结构.",
        default=azathoth_config_defaults.cluster_graph.use_lcc,
    )
    
    seed: int = Field(
        description="聚类算法的随机种子,用于确保聚类结果的可重现性,相同种子在相同数据上会产生一致的聚类结果.",
        default=azathoth_config_defaults.cluster_graph.seed,
    )
