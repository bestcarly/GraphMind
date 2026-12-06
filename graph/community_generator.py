"""
Copyright (c) 2025 yanguangshun. All rights reserved.

社区结构图生成器，专门用于生成社区关系的可视化图谱。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import json
import logging
from typing import Dict, List, Any, Optional
from .utils import GraphDataProcessor
from .renderer import D3GraphRenderer

logger = logging.getLogger(__name__)


class CommunityGraphGenerator:
    """
    社区结构图生成器。
    
    专门用于生成社区结构的可视化图谱，展示社区之间的层次关系和内容特征。
    """
    
    def __init__(self, output_dir: str = None):
        """
        初始化社区图谱生成器。
        
        Args:
            output_dir: 输出目录，默认为当前目录下的graph/output
        """
        self.logger = logger
        
        # 设置输出目录
        if output_dir:
            self.output_dir = output_dir
        else:
            current_dir = os.path.dirname(__file__)
            self.output_dir = os.path.join(current_dir, 'output')
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 初始化组件
        self.data_processor = GraphDataProcessor()
        self.renderer = D3GraphRenderer()
        
        self.logger.info(f"社区图谱生成器初始化完成，输出目录: {self.output_dir}")
    
    def generate_community_structure(self, communities: List[Dict], project_name: str = "项目",
                                   output_filename: str = "community_structure.png",
                                   width: int = 1000, height: int = 600,
                                   title: str = "社区结构图") -> Optional[str]:
        """
        生成社区结构图片。
        
        Args:
            communities: 社区数据列表
            project_name: 项目名称
            output_filename: 输出文件名
            width: 图片宽度
            height: 图片高度
            title: 图谱标题
            
        Returns:
            生成的图片文件路径，失败时返回None
        """
        try:
            self.logger.info(f"开始生成社区结构图: {len(communities)} 个社区")
            
            # 验证输入数据
            if not communities:
                self.logger.warning("社区数据为空，无法生成结构图")
                return None
            
            # Step 1: 处理社区数据为图数据格式
            self.logger.info("处理社区数据...")
            graph_data = self._process_community_data(communities, project_name)
            
            if not graph_data or not graph_data.get('nodes'):
                self.logger.error("社区数据处理失败或结果为空")
                return None
            
            # 添加标题到图数据
            graph_data['title'] = title
            
            # Step 2: 计算布局位置 - 使用环形布局更适合社区结构
            self.logger.info("计算社区布局...")
            graph_data['nodes'] = self._calculate_community_layout(
                nodes=graph_data['nodes'],
                width=width,
                height=height
            )
            
            # Step 3: 生成图片
            output_path = os.path.join(self.output_dir, output_filename)
            self.logger.info(f"生成社区结构图片: {output_path}")
            
            success = self.renderer.render_graph_image(
                graph_data=graph_data,
                output_path=output_path,
                width=width,
                height=height,
                wait_time=2000,  # 等待2秒让图形稳定
                title=title
            )
            
            if success and os.path.exists(output_path):
                self.logger.info(f"社区结构图生成成功: {output_filename}")
                return output_filename
            else:
                self.logger.error("社区结构图生成失败")
                return None
                
        except Exception as e:
            self.logger.error(f"生成社区结构图失败: {str(e)}")
            return None
    
    def _process_community_data(self, communities: List[Dict], project_name: str) -> Dict[str, Any]:
        """
        将社区数据处理为图数据格式。
        
        Args:
            communities: 社区数据列表
            project_name: 项目名称
            
        Returns:
            图数据字典，包含nodes和links
        """
        nodes = []
        links = []
        
        # 为每个社区创建节点
        for i, community in enumerate(communities):
            title = community.get('title', f'社区 {i+1}')
            size = community.get('size', 0)
            description = community.get('description', '')
            level = community.get('level', 0)
            
            # 根据社区大小确定节点大小和颜色
            node_size = min(max(size * 2 + 10, 15), 50)  # 节点大小在15-50之间
            
            # 根据社区层级确定颜色
            if level == 0:
                color = "#2E8B57"  # 根社区：深绿色
                border_color = "#1a5f3a"
            elif level == 1:
                color = "#4ECDC4"  # 一级社区：青色
                border_color = "#2a9d8d"
            else:
                color = "#87CEEB"  # 其他层级：浅蓝色
                border_color = "#4682B4"
            
            node = {
                'id': f"community_{i}",
                'label': title,
                'size': node_size,
                'color': color,
                'borderColor': border_color,
                'memberCount': size,
                'level': level,
                'description': description[:100] + '...' if len(description) > 100 else description,
                'type': 'community'
            }
            nodes.append(node)
        
        # 创建社区间的连接关系（简化版 - 基于大小和相似性）
        # 大社区连接到小社区，形成层次结构
        sorted_communities = sorted(enumerate(communities), key=lambda x: x[1].get('size', 0), reverse=True)
        
        for i, (idx1, comm1) in enumerate(sorted_communities):
            if i >= 3:  # 只为前3个大社区创建连接
                break
                
            for j, (idx2, comm2) in enumerate(sorted_communities[i+1:], i+1):
                if j >= i + 3:  # 每个大社区最多连接3个小社区
                    break
                
                # 根据社区大小差异确定连接强度
                size1 = comm1.get('size', 0)
                size2 = comm2.get('size', 0)
                
                if size1 > 0 and size2 > 0:
                    # 计算连接权重
                    weight = min(size1, size2) / max(size1, size2)
                    
                    link = {
                        'source': f"community_{idx1}",
                        'target': f"community_{idx2}",
                        'weight': weight,
                        'type': 'community_relation'
                    }
                    links.append(link)
        
        self.logger.info(f"社区数据处理完成: {len(nodes)} 个节点, {len(links)} 个连接")
        
        return {
            'nodes': nodes,
            'links': links,
            'metadata': {
                'type': 'community_structure',
                'project_name': project_name,
                'total_communities': len(communities)
            }
        }
    
    def _calculate_community_layout(self, nodes: List[Dict], width: int, height: int) -> List[Dict]:
        """
        计算社区节点的布局位置，使用环形布局。
        
        Args:
            nodes: 节点列表
            width: 画布宽度
            height: 画布高度
            
        Returns:
            添加了位置信息的节点列表
        """
        import math
        
        if not nodes:
            return nodes
        
        # 计算中心点和半径
        center_x = width / 2
        center_y = height / 2
        radius = min(width, height) * 0.3  # 使用30%的画布大小作为半径
        
        # 按社区大小排序，大社区放在内圈
        sorted_nodes = sorted(nodes, key=lambda x: x.get('memberCount', 0), reverse=True)
        
        # 为不同层级分配不同半径
        level_groups = {}
        for node in sorted_nodes:
            level = node.get('level', 0)
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(node)
        
        # 为每个层级分配位置
        for level, level_nodes in level_groups.items():
            level_radius = radius + level * 80  # 每个层级增加80像素半径
            level_radius = min(level_radius, min(width, height) * 0.45)  # 不超过画布的45%
            
            # 计算该层级节点的角度分布
            if len(level_nodes) == 1:
                # 单个节点放在中心或顶部
                angle = -math.pi / 2 if level == 0 else 0
                angles = [angle]
            else:
                # 多个节点均匀分布
                angles = [2 * math.pi * i / len(level_nodes) - math.pi / 2 for i in range(len(level_nodes))]
            
            # 为每个节点分配位置
            for i, node in enumerate(level_nodes):
                if level == 0 and len(level_nodes) == 1:
                    # 根社区如果只有一个，放在中心
                    node['x'] = center_x
                    node['y'] = center_y
                else:
                    angle = angles[i]
                    node['x'] = center_x + level_radius * math.cos(angle)
                    node['y'] = center_y + level_radius * math.sin(angle)
                
                # 确保节点在画布范围内
                node['x'] = max(50, min(width - 50, node['x']))
                node['y'] = max(50, min(height - 50, node['y']))
        
        self.logger.info(f"社区布局计算完成: {len(nodes)} 个节点")
        return sorted_nodes
    
    def get_community_stats(self, communities: List[Dict]) -> Dict[str, Any]:
        """
        获取社区统计信息。
        
        Args:
            communities: 社区数据列表
            
        Returns:
            统计信息字典
        """
        if not communities:
            return {}
        
        total_members = sum(comm.get('size', 0) for comm in communities)
        avg_size = total_members / len(communities) if communities else 0
        
        # 按层级统计
        level_stats = {}
        for comm in communities:
            level = comm.get('level', 0)
            if level not in level_stats:
                level_stats[level] = {'count': 0, 'total_members': 0}
            level_stats[level]['count'] += 1
            level_stats[level]['total_members'] += comm.get('size', 0)
        
        return {
            'total_communities': len(communities),
            'total_members': total_members,
            'average_size': avg_size,
            'largest_community': max(comm.get('size', 0) for comm in communities),
            'smallest_community': min(comm.get('size', 0) for comm in communities),
            'level_distribution': level_stats
        }
