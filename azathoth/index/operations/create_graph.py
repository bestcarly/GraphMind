"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于创建图结构的操作函数,提供从pandas数据框构建NetworkX图对象的功能,支持节点和边属性的自定义配置.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import networkx as nx
import pandas as pd


def create_graph(
    edges: pd.DataFrame,
    edge_attr: list[str | int] | None = None,
    nodes: pd.DataFrame | None = None,
    node_id: str = "title",
) -> nx.Graph:
    """
    从节点和边数据框创建NetworkX图对象.
    
    该函数基于pandas数据框构建图结构,支持:
    1. 从边数据框创建图的基本结构;
    2. 可选的边属性配置,如权重、类型等;
    3. 可选的节点数据添加,包含节点的详细属性;
    4. 灵活的节点ID列配置.
    
    参数:
        edges (pd.DataFrame): 边数据框,至少包含source和target列,定义图的连接关系.
        edge_attr (list[str | int] | None): 边属性列表,指定从边数据框中提取哪些列作为边的属性,默认为None.
        nodes (pd.DataFrame | None): 节点数据框,包含节点的详细属性信息,默认为None.
        node_id (str): 节点ID列名,用于标识节点的唯一标识符,默认为"title".
    
    返回:
        nx.Graph: 构建完成的NetworkX图对象,包含所有节点、边及其属性信息.
    """
    # 从边数据框创建基础图结构
    graph = nx.from_pandas_edgelist(edges, edge_attr=edge_attr)

    # 如果提供了节点数据,添加节点属性
    if nodes is not None:
        # 创建副本并设置节点ID为索引，避免修改原始DataFrame
        nodes_copy = nodes.set_index(node_id)
        # 添加节点及其属性到图中
        graph.add_nodes_from((n, dict(d)) for n, d in nodes_copy.iterrows())

    return graph
