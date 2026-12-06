"""
Copyright (c) 2025 yanguangshun. All rights reserved.

图数据处理工具, 负责数据转换和预处理.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
import math
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class GraphDataProcessor:
    """图数据处理器, 负责将原始数据转换为可视化格式."""
    
    def __init__(self, config=None):
        self.logger = logger
        self.config = config
    
    def process_graph_data(self, relationships: list[dict], entities: list[dict] | None = None, max_nodes: int = 30) -> dict[str, Any]:
        """
        处理图数据, 生成适合可视化的节点和边数据.
        
        Args:
            relationships: 关系数据列表
            entities: 实体数据列表(可选)
            max_nodes: 最大节点数量
            
        Returns
        -------
            Dict包含nodes和links数据
        """
        try:
            self.logger.info("开始处理图数据: %d 个关系", len(relationships))
            
            if not relationships:
                return {"nodes": [], "links": [], "stats": {"node_count": 0, "link_count": 0}}
            
            # 统计节点权重
            node_weights = {}
            entity_info = {}
            
            # 从entities中获取额外信息
            if entities:
                for entity in entities:
                    name = entity.get("title", entity.get("name", ""))
                    if name:
                        entity_info[name] = {
                            "type": entity.get("type", "实体"),
                            "description": entity.get("description", "")
                        }
            
            # 统计节点权重和度数
            for rel in relationships:
                source = rel.get("source", "")
                target = rel.get("target", "")
                weight = rel.get("weight", 1.0)
                
                if source:
                    if source not in node_weights:
                        node_weights[source] = {"weight": 0, "degree": 0}
                    node_weights[source]["weight"] += weight
                    node_weights[source]["degree"] += 1
                
                if target:
                    if target not in node_weights:
                        node_weights[target] = {"weight": 0, "degree": 0}
                    node_weights[target]["weight"] += weight
                    node_weights[target]["degree"] += 1
            
            # 根据配置决定是否使用智能节点筛选
            if self.config and self.config.enable_smart_filtering:
                # 使用智能节点筛选算法，优先选择连通性好的节点
                selected_nodes = self._select_connected_nodes(node_weights, relationships, max_nodes)
            else:
                # 使用传统的权重排序方法
                selected_nodes = sorted(
                    node_weights.items(),
                    key=lambda x: (x[1]["weight"], x[1]["degree"]),
                    reverse=True
                )[:max_nodes]
            selected_node_names = {name for name, _ in selected_nodes}
            
            # 生成节点数据
            nodes = []
            for i, (name, stats) in enumerate(selected_nodes):
                entity_data = entity_info.get(name, {})
                
                # 根据权重和度数确定节点大小和颜色
                size = self._calculate_node_size(stats["weight"], stats["degree"])
                color = self._get_node_color(stats["weight"], entity_data.get("type", "实体"))
                
                node = {
                    "id": name,
                    "name": name,
                    "size": size,
                    "color": color,
                    "weight": stats["weight"],
                    "degree": stats["degree"],
                    "type": entity_data.get("type", "实体"),
                    "description": entity_data.get("description", ""),
                    "importance": i  # 重要性排名
                }
                nodes.append(node)
            
            # 生成边数据,只包含选中节点间的关系
            links = []
            for rel in relationships:
                source = rel.get("source", "")
                target = rel.get("target", "")
                
                if source in selected_node_names and target in selected_node_names:
                    link = {
                        "source": source,
                        "target": target,
                        "weight": rel.get("weight", 1.0),
                        "type": rel.get("type", "关联"),
                        "description": rel.get("description", "")
                    }
                    links.append(link)
            
            # 显示这100个节点之间的所有边，不限制边数量
            # 按关系权重排序，但保留所有相关边
            links = sorted(links, key=lambda x: x["weight"], reverse=True)
            
            result = {
                "nodes": nodes,
                "links": links,
                "stats": {
                    "node_count": len(nodes),
                    "link_count": len(links),
                    "max_weight": max((n["weight"] for n in nodes), default=0),
                    "total_relationships": len(relationships)
                }
            }
            
            self.logger.info("图数据处理完成: %d 个节点, %d 条边", len(nodes), len(links))
            return result
            
        except Exception:
            self.logger.exception("图数据处理失败")
            return {"nodes": [], "links": [], "stats": {"node_count": 0, "link_count": 0}}
    
    def _calculate_connectivity_quality(self, node_name: str, adjacency: dict, selected_names: set) -> float:
        """
        计算节点的连通性质量.
        
        Args:
            node_name: 节点名称
            adjacency: 邻接表
            selected_names: 已选中的节点名称集合
            
        Returns:
            连通性质量得分 (0-1)
        """
        neighbors = adjacency.get(node_name, set())
        if not neighbors:
            return 0.0
        
        # 计算与已选节点的连接比例
        connected_to_selected = len(neighbors.intersection(selected_names))
        total_neighbors = len(neighbors)
        
        if total_neighbors == 0:
            return 0.0
        
        # 连通性质量 = 与已选节点的连接数 / 总邻居数
        connectivity_quality = connected_to_selected / total_neighbors
        
        # 如果与已选节点有连接，给予额外奖励
        if connected_to_selected > 0:
            connectivity_quality += 0.3
        
        return min(connectivity_quality, 1.0)
    
    def _select_connected_nodes(self, node_weights: dict, relationships: list[dict], max_nodes: int) -> list[tuple]:
        """
        智能节点筛选算法，优先选择连通性好的节点，避免孤立节点.
        
        Args:
            node_weights: 节点权重字典
            relationships: 关系列表
            max_nodes: 最大节点数量
            
        Returns:
            选中的节点列表 [(name, stats), ...]
        """
        try:
            # 构建邻接表
            adjacency = {}
            for rel in relationships:
                source = rel.get("source", "")
                target = rel.get("target", "")
                if source and target:
                    if source not in adjacency:
                        adjacency[source] = set()
                    if target not in adjacency:
                        adjacency[target] = set()
                    adjacency[source].add(target)
                    adjacency[target].add(source)
            
            # 计算每个节点的连通性得分
            connectivity_scores = {}
            for node_name, stats in node_weights.items():
                # 基础得分：权重 + 度数
                base_score = stats["weight"] + stats["degree"] * 2
                
                # 连通性奖励：如果节点有很多邻居，给予额外得分
                neighbors = adjacency.get(node_name, set())
                connectivity_bonus = len(neighbors) * 0.5
                
                # 邻居质量奖励：如果邻居节点也很重要，给予额外得分
                neighbor_quality = 0
                for neighbor in neighbors:
                    if neighbor in node_weights:
                        neighbor_quality += node_weights[neighbor]["weight"] * 0.1
                
                connectivity_scores[node_name] = {
                    "score": base_score + connectivity_bonus + neighbor_quality,
                    "stats": stats,
                    "neighbors": len(neighbors)
                }
            
            # 按连通性得分排序
            sorted_by_connectivity = sorted(
                connectivity_scores.items(),
                key=lambda x: x[1]["score"],
                reverse=True
            )
            
            # 选择节点，确保连通性
            selected = []
            selected_names = set()
            
            # 首先选择得分最高的节点作为种子
            if sorted_by_connectivity:
                seed_name, seed_data = sorted_by_connectivity[0]
                selected.append((seed_name, seed_data["stats"]))
                selected_names.add(seed_name)
            
            # 然后选择与已选节点有连接的节点
            for node_name, node_data in sorted_by_connectivity[1:]:
                if len(selected) >= max_nodes:
                    break
                
                # 检查是否与已选节点有连接
                has_connection = False
                for selected_name in selected_names:
                    if (node_name in adjacency.get(selected_name, set()) or 
                        selected_name in adjacency.get(node_name, set())):
                        has_connection = True
                        break
                
                # 计算连通性质量
                connectivity_quality = self._calculate_connectivity_quality(node_name, adjacency, selected_names)
                
                # 获取配置参数
                max_isolated = getattr(self.config, 'max_isolated_nodes', 3) if self.config else 3
                min_connectivity_threshold = getattr(self.config, 'min_connectivity_threshold', 0.1) if self.config else 0.1
                
                # 更严格的选择条件
                should_select = False
                
                if has_connection:
                    # 如果有连接，检查连通性质量
                    if connectivity_quality >= min_connectivity_threshold:
                        should_select = True
                elif max_isolated > 0 and len(selected) < max_nodes * 0.1:
                    # 只有在允许孤立节点且节点数量很少时才考虑孤立节点
                    should_select = True
                
                if should_select:
                    selected.append((node_name, node_data["stats"]))
                    selected_names.add(node_name)
            
            # 如果选中的节点太少，补充一些高权重节点，但严格限制孤立节点
            if len(selected) < max_nodes * 0.7:  # 提高阈值，确保有足够的节点
                for node_name, node_data in sorted_by_connectivity:
                    if len(selected) >= max_nodes:
                        break
                    if node_name not in selected_names:
                        # 检查是否与已选节点有连接
                        has_connection = False
                        connection_count = 0
                        for selected_name in selected_names:
                            if (node_name in adjacency.get(selected_name, set()) or 
                                selected_name in adjacency.get(node_name, set())):
                                has_connection = True
                                connection_count += 1
                        
                        # 只选择有连接的节点，且连接数要足够多
                        if has_connection and connection_count >= 1:
                            connectivity_quality = self._calculate_connectivity_quality(node_name, adjacency, selected_names)
                            min_connectivity_threshold = getattr(self.config, 'min_connectivity_threshold', 0.1) if self.config else 0.1
                            
                            # 降低连通性质量要求，但必须有连接
                            if connectivity_quality >= min_connectivity_threshold * 0.2:
                                selected.append((node_name, node_data["stats"]))
                                selected_names.add(node_name)
                        # 完全移除孤立节点的添加逻辑
            
            self.logger.info("智能节点筛选完成: 从 %d 个节点中选择了 %d 个连通性好的节点", 
                           len(node_weights), len(selected))
            
            return selected
            
        except Exception:
            self.logger.exception("智能节点筛选失败，回退到简单排序")
            # 回退到原来的简单排序方法
            return sorted(
                node_weights.items(),
                key=lambda x: (x[1]["weight"], x[1]["degree"]),
                reverse=True
            )[:max_nodes]
    
    def _calculate_node_size(self, weight: float, degree: int) -> int:
        """根据权重和度数计算节点大小."""
        # 基础大小
        base_size = 20
        
        # 权重影响<0-30>
        weight_factor = min(30, weight * 2)
        
        # 度数影响<0-20>
        degree_factor = min(20, degree * 3)
        
        return int(base_size + weight_factor + degree_factor)
    
    def _get_node_color(self, weight: float, entity_type: str) -> str:
        """根据权重和类型确定节点颜色 - 高贵紫色, 温和蓝色, 充满活力绿色的设计风格."""
        # 根据实际权重分布调整颜色分级，让图谱显示更多色彩
        if weight >= 1000:
            # 超级核心节点（权重1000+）: 深蓝色
            return "#2055f3"
        elif weight >= 200:
            # 极高权重节点（权重200-999）: 温和的薄荷绿  
            return "#4ECDC4"
        elif weight >= 80:
            # 高权重节点（权重80-199）: 浅紫色
            return "#8193ff"
        elif weight >= 30:
            # 中等权重节点（权重30-79）: 荧光绿
            return "#00ff41"
        else:
            # 低权重节点（权重<30）: 灰紫色
            return "#9575cd"
    
    def calculate_layout_positions(self, nodes: list[dict], links: list[dict],
                                  width: int = 1000, height: int = 600) -> list[dict]:
        """
        计算节点的初始布局位置(使用改进的力导向布局).
        
        Args:
            nodes: 节点列表
            links: 边列表
            width: 画布宽度
            height: 画布高度
            
        Returns
        -------
            带有x, y坐标的节点列表
        """
        try:
            if not nodes:
                return []
            
            center_x, center_y = width // 2, height // 2
            
            if len(nodes) == 1:
                # 单个节点放在中心
                nodes[0]["x"] = center_x
                nodes[0]["y"] = center_y
                return nodes
            
            # 使用改进的力导向布局算法
            return self._calculate_force_directed_layout(nodes, links, center_x, center_y, width, height)
            
        except Exception:
            self.logger.exception("布局计算失败，回退到简单布局")
            return self._fallback_circular_layout(nodes, center_x, center_y, width, height)
    
    def _calculate_force_directed_layout(self, nodes: list[dict], links: list[dict],
                                       center_x: int, center_y: int, width: int, height: int) -> list[dict]:
        """
        使用力导向布局算法计算节点位置.
        
        Args:
            nodes: 节点列表
            links: 边列表
            center_x: 中心X坐标
            center_y: 中心Y坐标
            width: 画布宽度
            height: 画布高度
            
        Returns:
            带有x, y坐标的节点列表
        """
        try:
            import networkx as nx
            import numpy as np
            
            # 创建NetworkX图
            G = nx.Graph()
            
            # 添加节点
            for node in nodes:
                G.add_node(node['id'], **node)
            
            # 添加边
            for link in links:
                source = link.get("source", "")
                target = link.get("target", "")
                weight = link.get("weight", 1.0)
                if source and target:
                    G.add_edge(source, target, weight=weight)
            
            # 找到权重最高的节点
            max_weight_node = max(nodes, key=lambda n: n.get('weight', 0))['id']
            
            # 回到最基本的spring布局，但使用保守参数确保节点可见
            pos = nx.spring_layout(
                G,
                k=1.0,  # 固定间距
                iterations=50,  # 减少迭代次数
                seed=42
            )
            
            # 简单的坐标归一化
            if pos:
                # 获取坐标范围
                x_coords = [pos[node][0] for node in pos]
                y_coords = [pos[node][1] for node in pos]
                
                min_x, max_x = min(x_coords), max(x_coords)
                min_y, max_y = min(y_coords), max(y_coords)
                
                x_range = max_x - min_x if max_x != min_x else 1.0
                y_range = max_y - min_y if max_y != min_y else 1.0
                
                # 使用保守的边距
                margin = 150
                canvas_w = width - 2 * margin
                canvas_h = height - 2 * margin
                
                # 为每个节点设置坐标
                for node in nodes:
                    node_id = node['id']
                    if node_id in pos:
                        # 归一化并映射到画布
                        norm_x = (pos[node_id][0] - min_x) / x_range
                        norm_y = (pos[node_id][1] - min_y) / y_range
                        
                        node['x'] = margin + norm_x * canvas_w
                        node['y'] = margin + norm_y * canvas_h
                    else:
                        # 备用位置
                        node['x'] = center_x
                        node['y'] = center_y
            
            self.logger.info(f"力导向布局计算完成: {len(nodes)} 个节点")
            return nodes
            
        except ImportError:
            self.logger.warning("NetworkX未安装，回退到圆形布局")
            return self._fallback_circular_layout(nodes, center_x, center_y, width, height)
        except Exception:
            self.logger.exception("力导向布局计算失败，回退到圆形布局")
            return self._fallback_circular_layout(nodes, center_x, center_y, width, height)
    
    def _calculate_connected_layout(self, nodes: list[dict], adjacency: dict, 
                                   center_x: int, center_y: int, width: int, height: int) -> list[dict]:
        """
        计算连通性感知的布局位置.
        
        Args:
            nodes: 节点列表
            adjacency: 邻接表
            center_x: 中心X坐标
            center_y: 中心Y坐标
            width: 画布宽度
            height: 画布高度
            
        Returns:
            带有x, y坐标的节点列表
        """
        try:
            # 找到连通组件
            components = self._find_connected_components(nodes, adjacency)
            
            if len(components) == 1:
                # 所有节点都在一个连通组件中，使用紧凑布局
                return self._layout_single_component(nodes, adjacency, center_x, center_y, width, height)
            else:
                # 多个连通组件，只保留最大的组件，忽略孤立节点
                largest_component = max(components, key=len)
                self.logger.info("检测到 %d 个连通组件，选择最大的组件 (%d 个节点)", 
                               len(components), len(largest_component))
                
                # 只布局最大的连通组件
                largest_nodes = [node for node in nodes if node['id'] in [n['id'] for n in largest_component]]
                return self._layout_single_component(largest_nodes, adjacency, center_x, center_y, width, height)
                
        except Exception:
            self.logger.exception("连通性布局计算失败，回退到圆形布局")
            return self._fallback_circular_layout(nodes, center_x, center_y, width, height)
    
    def _find_connected_components(self, nodes: list[dict], adjacency: dict) -> list[list[dict]]:
        """找到连通组件."""
        visited = set()
        components = []
        node_dict = {node["id"]: node for node in nodes}
        
        for node in nodes:
            if node["id"] not in visited:
                component = []
                stack = [node["id"]]
                
                while stack:
                    current = stack.pop()
                    if current not in visited:
                        visited.add(current)
                        if current in node_dict:
                            component.append(node_dict[current])
                        
                        # 添加邻居节点
                        for neighbor in adjacency.get(current, set()):
                            if neighbor not in visited and neighbor in node_dict:
                                stack.append(neighbor)
                
                if component:
                    components.append(component)
        
        # 按组件大小排序，最大的在前
        components.sort(key=len, reverse=True)
        return components
    
    def _layout_single_component(self, nodes: list[dict], adjacency: dict, 
                                center_x: int, center_y: int, width: int, height: int) -> list[dict]:
        """为单个连通组件计算布局."""
        # 使用层次化布局，重要节点居中
        radius = min(width, height) * 0.25
        
        # 按重要性排序
        sorted_nodes = sorted(nodes, key=lambda n: n.get("importance", 0))
        
        for i, node in enumerate(sorted_nodes):
            if i == 0:
                # 最重要的节点放在中心
                node["x"] = center_x
                node["y"] = center_y
            else:
                # 其他节点围绕中心分布
                angle = 2 * math.pi * i / max(len(nodes) - 1, 1)
                # 根据重要性调整距离
                importance_factor = 1 - (node.get("importance", 0) / max(len(nodes), 1)) * 0.3
                node_radius = radius * importance_factor
                
                node["x"] = center_x + node_radius * math.cos(angle)
                node["y"] = center_y + node_radius * math.sin(angle)
        
        return nodes
    
    def _layout_multiple_components(self, components: list[list[dict]], 
                                   center_x: int, center_y: int, width: int, height: int) -> list[dict]:
        """为多个连通组件计算布局."""
        result = []
        
        if not components:
            return result
        
        # 主组件（最大的）放在中心
        main_component = components[0]
        main_radius = min(width, height) * 0.2
        
        for i, node in enumerate(main_component):
            if i == 0:
                node["x"] = center_x
                node["y"] = center_y
            else:
                angle = 2 * math.pi * i / max(len(main_component) - 1, 1)
                node["x"] = center_x + main_radius * math.cos(angle)
                node["y"] = center_y + main_radius * math.sin(angle)
        
        result.extend(main_component)
        
        # 其他组件围绕主组件分布
        if len(components) > 1:
            outer_radius = min(width, height) * 0.35
            component_angle_step = 2 * math.pi / (len(components) - 1)
            
            for i, component in enumerate(components[1:], 1):
                component_center_angle = component_angle_step * (i - 1)
                component_center_x = center_x + outer_radius * math.cos(component_center_angle)
                component_center_y = center_y + outer_radius * math.sin(component_center_angle)
                
                # 为组件内的节点计算位置
                component_radius = min(width, height) * 0.08
                for j, node in enumerate(component):
                    if len(component) == 1:
                        node["x"] = component_center_x
                        node["y"] = component_center_y
                    else:
                        angle = 2 * math.pi * j / len(component)
                        node["x"] = component_center_x + component_radius * math.cos(angle)
                        node["y"] = component_center_y + component_radius * math.sin(angle)
                
                result.extend(component)
        
        return result
    
    def _fallback_circular_layout(self, nodes: list[dict], center_x: int, center_y: int, 
                                 width: int, height: int) -> list[dict]:
        """回退到简单的圆形布局."""
        radius = min(width, height) * 0.3
        
        for i, node in enumerate(nodes):
            angle = 2 * math.pi * i / len(nodes)
            node_radius = radius * (1 - node.get("importance", 0) * 0.1 / len(nodes))
            
            node["x"] = center_x + node_radius * math.cos(angle)
            node["y"] = center_y + node_radius * math.sin(angle)
        
        return nodes
    
    def export_graph_data(self, graph_data: dict[str, Any], output_path: str) -> bool:
        """
        导出图数据到JSON文件。.
        
        Args:
            graph_data: 处理后的图数据
            output_path: 输出文件路径
            
        Returns
        -------
            是否成功
        """
        try:
            with Path(output_path).open("w", encoding="utf-8") as f:
                json.dump(graph_data, f, ensure_ascii=False, indent=2)
            
            self.logger.info("图数据已导出到: %s", output_path)
            return True
            
        except Exception:
            self.logger.exception("图数据导出失败")
            return False
