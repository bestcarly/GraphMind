"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了图聚类相关的核心功能,包括层次化Leiden聚类算法的应用和社区发现,为图谱分析提供社区结构识别能力.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging

import networkx as nx
from graspologic.partition import hierarchical_leiden

from azathoth.index.utils.stable_lcc import stable_largest_connected_component

Communities = list[tuple[int, int, int, list[str]]]


log = logging.getLogger(__name__)


def cluster_graph(
    graph: nx.Graph,
    max_cluster_size: int,
    use_lcc: bool,
    seed: int | None = None,
) -> Communities:
    """
    对图应用层次化聚类算法进行社区发现.
    
    该函数使用Leiden算法对输入图进行层次化聚类,识别出图中的社区结构.
    支持配置最大聚类大小、是否使用最大连通分量、随机种子等参数.
    
    参数:
        graph (nx.Graph): 待聚类的NetworkX图对象.
        max_cluster_size (int): 单个聚类的最大节点数量,用于控制社区规模.
        use_lcc (bool): 是否仅对图的最大连通分量进行聚类.
        seed (int | None): 随机种子,用于确保聚类结果的可重现性,默认为None.
    
    返回:
        Communities: 社区列表,每个元素为(层级, 聚类ID, 父聚类ID, 节点列表)的元组.
    """
    # 检查图是否为空
    if len(graph.nodes) == 0:
        log.warning("图没有节点")
        return []

    # 计算Leiden社区结构和层次映射
    node_id_to_community_map, parent_mapping = _compute_leiden_communities(
        graph=graph,
        max_cluster_size=max_cluster_size,
        use_lcc=use_lcc,
        seed=seed,
    )

    # 获取所有层级并排序
    levels = sorted(node_id_to_community_map.keys())

    # 按层级和聚类ID组织节点
    clusters: dict[int, dict[int, list[str]]] = {}
    for level in levels:
        result = {}
        clusters[level] = result
        for node_id, raw_community_id in node_id_to_community_map[level].items():
            community_id = raw_community_id
            if community_id not in result:
                result[community_id] = []
            result[community_id].append(node_id)

    # 构建最终的社区结果列表
    results: Communities = []
    for level in clusters:
        for cluster_id, nodes in clusters[level].items():
            results.append((level, cluster_id, parent_mapping[cluster_id], nodes))
    return results


def _compute_leiden_communities(
    graph: nx.Graph | nx.DiGraph,
    max_cluster_size: int,
    use_lcc: bool,
    seed: int | None = None,
) -> tuple[dict[int, dict[str, int]], dict[int, int]]:
    """
    计算Leiden社区结构和层次映射关系.
    
    此函数是从graph_intelligence项目改编而来,使用层次化Leiden算法
    对图进行社区发现,并返回节点到社区的映射和社区层次结构.
    
    参数:
        graph (nx.Graph | nx.DiGraph): 待分析的图对象,支持有向图和无向图.
        max_cluster_size (int): 单个聚类的最大节点数量限制.
        use_lcc (bool): 是否仅使用图的最大连通分量进行聚类.
        seed (int | None): 算法的随机种子,确保结果可重现.
    
    返回:
        tuple: 包含两个元素的元组:
            - dict[int, dict[str, int]]: 节点ID到社区映射,按层级组织
            - dict[int, int]: 社区层次结构映射,记录父子关系
    """
    # 如果启用LCC,提取最大连通分量
    if use_lcc:
        graph = stable_largest_connected_component(graph)

    # 应用层次化Leiden聚类算法
    community_mapping = hierarchical_leiden(
        graph, max_cluster_size=max_cluster_size, random_seed=seed
    )
    
    # 构建结果数据结构
    results: dict[int, dict[str, int]] = {}
    hierarchy: dict[int, int] = {}
    
    # 处理每个分区结果
    for partition in community_mapping:
        # 按层级组织节点到社区的映射
        results[partition.level] = results.get(partition.level, {})
        results[partition.level][partition.node] = partition.cluster

        # 记录社区的父子层次关系
        hierarchy[partition.cluster] = (
            partition.parent_cluster if partition.parent_cluster is not None else -1
        )

    return results, hierarchy
