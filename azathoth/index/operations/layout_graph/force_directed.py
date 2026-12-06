"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现了基于力导向算法的图布局，确保所有节点都在画布范围内显示.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-15
"""

import logging
import traceback
from typing import Any

import networkx as nx
import numpy as np

from azathoth.index.operations.layout_graph.typing import (
    GraphLayout,
    NodePosition,
)
from azathoth.index.typing.error_handler import ErrorHandlerFn

log = logging.getLogger(__name__)


def run(
    graph: nx.Graph,
    on_error: ErrorHandlerFn,
    layout_type: str = "spring",
    canvas_size: float = 1000.0,
    iterations: int = 50,
    **kwargs: Any,
) -> GraphLayout:
    """
    使用力导向算法计算图布局.
    
    Args:
        graph: NetworkX图对象
        on_error: 错误处理函数
        layout_type: 布局类型 ("spring", "kamada_kawai", "circular", "random")
        canvas_size: 画布大小，用于坐标归一化
        iterations: 迭代次数（仅对spring布局有效）
        **kwargs: 其他布局参数
        
    Returns:
        图布局结果
    """
    try:
        nodes = list(graph.nodes)
        if not nodes:
            return []
            
        # 根据布局类型选择算法
        if layout_type == "spring":
            pos = nx.spring_layout(
                graph, 
                k=canvas_size/10,  # 节点间距离
                iterations=iterations,
                seed=42,
                **kwargs
            )
        elif layout_type == "kamada_kawai":
            pos = nx.kamada_kawai_layout(graph, **kwargs)
        elif layout_type == "circular":
            pos = nx.circular_layout(graph, **kwargs)
        elif layout_type == "random":
            pos = nx.random_layout(graph, seed=42, **kwargs)
        else:
            # 默认使用spring布局
            pos = nx.spring_layout(graph, k=canvas_size/10, iterations=iterations, seed=42)
        
        # 归一化坐标到画布范围内
        pos = _normalize_positions(pos, canvas_size)
        
        # 转换为NodePosition对象
        result = []
        for node_id in nodes:
            node = graph.nodes[node_id]
            cluster = node.get("cluster", node.get("community", -1))
            size = node.get("degree", node.get("size", 0))
            
            result.append(
                NodePosition(
                    x=float(pos[node_id][0]),
                    y=float(pos[node_id][1]),
                    label=str(node_id),
                    size=int(size),
                    cluster=str(int(cluster)),
                )
            )
        
        return result
        
    except Exception as e:
        log.exception(f"Error running {layout_type} layout")
        on_error(e, traceback.format_exc(), None)
        
        # 返回零布局作为后备
        result = []
        for node_id in nodes:
            node = graph.nodes[node_id]
            cluster = node.get("cluster", node.get("community", -1))
            size = node.get("degree", node.get("size", 0))
            
            result.append(
                NodePosition(
                    x=0.0,
                    y=0.0,
                    label=str(node_id),
                    size=int(size),
                    cluster=str(int(cluster)),
                )
            )
        return result


def _normalize_positions(pos: dict, canvas_size: float) -> dict:
    """
    将位置坐标归一化到画布范围内.
    
    Args:
        pos: 原始位置字典
        canvas_size: 画布大小
        
    Returns:
        归一化后的位置字典
    """
    if not pos:
        return pos
    
    # 获取所有坐标
    x_coords = [pos[node][0] for node in pos]
    y_coords = [pos[node][1] for node in pos]
    
    # 计算边界
    min_x, max_x = min(x_coords), max(x_coords)
    min_y, max_y = min(y_coords), max(y_coords)
    
    # 计算范围
    x_range = max_x - min_x if max_x != min_x else 1.0
    y_range = max_y - min_y if max_y != min_y else 1.0
    
    # 归一化到[-canvas_size/2, canvas_size/2]范围
    normalized_pos = {}
    for node in pos:
        # 归一化到[0, 1]
        norm_x = (pos[node][0] - min_x) / x_range
        norm_y = (pos[node][1] - min_y) / y_range
        
        # 映射到画布范围
        canvas_x = (norm_x - 0.5) * canvas_size
        canvas_y = (norm_y - 0.5) * canvas_size
        
        normalized_pos[node] = (canvas_x, canvas_y)
    
    return normalized_pos


def run_weighted_layout(
    graph: nx.Graph,
    on_error: ErrorHandlerFn,
    canvas_size: float = 1000.0,
    iterations: int = 100,
    weight_attr: str = "weight",
) -> GraphLayout:
    """
    使用权重感知的力导向布局算法.
    
    Args:
        graph: NetworkX图对象
        on_error: 错误处理函数
        canvas_size: 画布大小
        iterations: 迭代次数
        weight_attr: 权重属性名
        
    Returns:
        图布局结果
    """
    try:
        nodes = list(graph.nodes)
        if not nodes:
            return []
        
        # 使用权重感知的spring布局
        pos = nx.spring_layout(
            graph,
            k=canvas_size/8,  # 根据权重调整节点间距离
            iterations=iterations,
            weight=weight_attr,
            seed=42,
        )
        
        # 归一化坐标
        pos = _normalize_positions(pos, canvas_size)
        
        # 转换为NodePosition对象
        result = []
        for node_id in nodes:
            node = graph.nodes[node_id]
            cluster = node.get("cluster", node.get("community", -1))
            size = node.get("degree", node.get("size", 0))
            
            result.append(
                NodePosition(
                    x=float(pos[node_id][0]),
                    y=float(pos[node_id][1]),
                    label=str(node_id),
                    size=int(size),
                    cluster=str(int(cluster)),
                )
            )
        
        return result
        
    except Exception as e:
        log.exception("Error running weighted layout")
        on_error(e, traceback.format_exc(), None)
        
        # 返回零布局作为后备
        result = []
        for node_id in nodes:
            node = graph.nodes[node_id]
            cluster = node.get("cluster", node.get("community", -1))
            size = node.get("degree", node.get("size", 0))
            
            result.append(
                NodePosition(
                    x=0.0,
                    y=0.0,
                    label=str(node_id),
                    size=int(size),
                    cluster=str(int(cluster)),
                )
            )
        return result
