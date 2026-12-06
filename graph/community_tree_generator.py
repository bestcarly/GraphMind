"""
Copyright (c) 2025 yanguangshun. All rights reserved.

社区树形结构图生成器，专门用于生成层次化的社区结构图。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import os
import logging
from typing import Dict, List, Any, Optional
from graph.tree_renderer import D3TreeRenderer

logger = logging.getLogger(__name__)


class CommunityTreeGenerator:
    """
    社区树形结构图生成器。
    
    专门用于生成社区的层次化结构图，展示社区之间的父子关系。
    """
    
    def __init__(self, output_dir: str = None):
        """
        初始化社区树形图生成器。
        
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
        
        # 初始化树形图渲染器
        self.renderer = D3TreeRenderer()
    
    def generate_community_tree(self, structure_data: Dict[str, Any] = None, project_name: str = "项目", 
                               width: int = 1200, height: int = 800, config: Any = None) -> Optional[str]:
        """
        生成社区树形结构图。
        
        Args:
            structure_data: 社区结构数据（可选，将从community_reports.parquet读取）
            project_name: 项目名称
            width: 图片宽度
            height: 图片高度
            config: 配置对象，用于获取项目路径
            
        Returns:
            生成的图片文件名，失败时返回None
        """
        try:
            self.logger.info(f"开始生成社区树形图: {project_name}")
            
            # 直接从community_reports.parquet读取数据
            tree_data = self._load_community_tree_from_parquet(config, project_name)
            
            if not tree_data:
                self.logger.warning("无法从community_reports.parquet加载社区结构数据")
                # 如果parquet读取失败，尝试使用传入的structure_data
                if structure_data:
                    tree_data = self._process_structure_to_tree(structure_data, project_name)
                
                if not tree_data:
                    self.logger.warning("社区结构数据为空")
                    return None
            
            # 生成输出文件名
            # 使用输出目录的父目录名作为项目名称
            if self.output_dir:
                project_path_name = os.path.basename(os.path.dirname(self.output_dir))
            else:
                project_path_name = project_name
            output_filename = f"community_structure_{project_path_name}.png"
            output_path = os.path.abspath(os.path.join(self.output_dir, output_filename))
            
            # 生成图片标题
            title = f"{project_name} - 社区结构树"
            
            # 调试输出树形数据结构
            self.logger.info(f"树形数据结构: {self._debug_tree_structure(tree_data)}")
            
            # 使用渲染器生成图片
            success = self.renderer.render_tree_image(
                tree_data=tree_data,
                output_path=output_path,
                width=width,
                height=height,
                wait_time=3000,  # 等待3秒让图形稳定
                title=title
            )
            
            if success and os.path.exists(output_path):
                self.logger.info(f"社区树形图生成成功: {output_filename}")
                return output_filename
            else:
                self.logger.error("社区树形图生成失败")
                return None
                
        except Exception as e:
            self.logger.error(f"生成社区树形图失败: {str(e)}")
            return None
    
    def _process_structure_to_tree(self, structure_data: Dict[str, Any], project_name: str) -> Optional[Dict[str, Any]]:
        """
        将社区结构数据转换为真正的树形数据格式，建立父子关系。
        
        Args:
            structure_data: 社区结构数据
            project_name: 项目名称
            
        Returns:
            树形数据字典
        """
        try:
            levels = structure_data.get('levels', [])
            if not levels:
                return None
            
            # 收集所有社区并建立父子关系映射
            all_communities = []
            level_map = {}
            
            for level_info in levels:
                level_num = level_info.get('level', 0)
                communities = level_info.get('communities', [])
                level_map[level_num] = communities
                for comm in communities:
                    comm['level'] = level_num  # 确保每个社区都有层级信息
                all_communities.extend(communities)
            
            # 建立父子关系：通过名称包含关系、共同关键词等
            parent_child_map = self._build_parent_child_relationships(all_communities)
            
            # 找到根节点（没有父节点的节点）
            root_communities = []
            for comm in all_communities:
                comm_id = comm.get('id', comm.get('title', ''))
                if comm_id not in parent_child_map or not parent_child_map[comm_id]['parent']:
                    root_communities.append(comm)
            
            # 构建树形结构
            if len(root_communities) == 1:
                # 单根节点
                root_data = self._build_tree_node_with_children(root_communities[0], parent_child_map, all_communities)
            else:
                # 多根节点，创建虚拟根节点
                root_data = {
                    "name": f"{project_name}社区结构",
                    "size": sum(c.get('size', 0) for c in all_communities),
                    "description": f"包含{len(all_communities)}个社区的层次化结构",
                    "level": -1,
                    "children": []
                }
                
                # 为每个根社区构建子树
                for root_comm in root_communities:
                    child_tree = self._build_tree_node_with_children(root_comm, parent_child_map, all_communities)
                    root_data["children"].append(child_tree)
            
            return root_data
            
        except Exception as e:
            self.logger.error(f"转换树形数据失败: {str(e)}")
            return None
    
    def _build_parent_child_relationships(self, communities: List[Dict[str, Any]]) -> Dict[str, Dict]:
        """
        建立社区间的父子关系。
        
        基于以下规则建立关系：
        1. 名称包含关系（较短的名称包含在较长的名称中，则较短的是父节点）
        2. 层级关系（较低层级的是较高层级的父节点）
        3. 关键词匹配关系
        
        Args:
            communities: 社区列表
            
        Returns:
            父子关系映射字典
        """
        relationship_map = {}
        
        # 初始化每个社区的关系信息
        for comm in communities:
            comm_id = comm.get('id', comm.get('title', ''))
            relationship_map[comm_id] = {
                'community': comm,
                'parent': None,
                'children': []
            }
        
        # 建立父子关系
        for i, comm1 in enumerate(communities):
            comm1_id = comm1.get('id', comm1.get('title', ''))
            comm1_title = comm1.get('title', '').strip()
            comm1_level = comm1.get('level', 0)
            
            for j, comm2 in enumerate(communities):
                if i == j:
                    continue
                    
                comm2_id = comm2.get('id', comm2.get('title', ''))
                comm2_title = comm2.get('title', '').strip()
                comm2_level = comm2.get('level', 0)
                
                # 规则1：层级关系（层级低的是层级高的父节点）
                if comm1_level < comm2_level:
                    # 检查是否有关键词重叠
                    if self._has_keyword_overlap(comm1_title, comm2_title):
                        if relationship_map[comm2_id]['parent'] is None:
                            relationship_map[comm2_id]['parent'] = comm1_id
                            relationship_map[comm1_id]['children'].append(comm2_id)
                
                # 规则2：名称包含关系
                elif comm1_level == comm2_level:
                    # 检查较短的名称是否是较长名称的子集
                    shorter, longer = (comm1_title, comm2_title) if len(comm1_title) < len(comm2_title) else (comm2_title, comm1_title)
                    shorter_id, longer_id = (comm1_id, comm2_id) if len(comm1_title) < len(comm2_title) else (comm2_id, comm1_id)
                    
                    if len(shorter) > 0 and shorter in longer and len(shorter) < len(longer) * 0.8:
                        if relationship_map[longer_id]['parent'] is None:
                            relationship_map[longer_id]['parent'] = shorter_id
                            relationship_map[shorter_id]['children'].append(longer_id)
        
        return relationship_map
    
    def _has_keyword_overlap(self, title1: str, title2: str) -> bool:
        """检查两个标题是否有关键词重叠。"""
        if not title1 or not title2:
            return False
        
        # 先检查直接包含关系
        if title1 in title2 or title2 in title1:
            return True
        
        # 提取关键词（去除常见的连接词）
        stop_words = {'与', '和', '的', '在', '上', '下', '中', '及', '其', '等', '、', '，', '。', '社区', '产品', '集团', '公司'}
        
        # 使用更智能的分词方式
        import re
        
        # 提取中文词汇（包括单字和多字词汇）
        # 先提取2-4字的词汇，然后再提取单字作为补充
        words1 = set(re.findall(r'[\u4e00-\u9fff]{2,4}', title1))
        words2 = set(re.findall(r'[\u4e00-\u9fff]{2,4}', title2))
        
        # 添加单字词汇作为补充（但要过滤常见字）
        single_chars1 = set(re.findall(r'[\u4e00-\u9fff]', title1))
        single_chars2 = set(re.findall(r'[\u4e00-\u9fff]', title2))
        
        # 过滤掉过于常见的单字
        common_single_chars = {'的', '与', '和', '在', '上', '下', '中', '及', '其', '等', '了', '是', '有', '为', '到', '以', '从', '这', '那'}
        single_chars1 = {w for w in single_chars1 if w not in common_single_chars}
        single_chars2 = {w for w in single_chars2 if w not in common_single_chars}
        
        # 合并词汇集合
        words1.update(single_chars1)
        words2.update(single_chars2)
        
        # 过滤停用词
        words1 = {w for w in words1 if w not in stop_words}
        words2 = {w for w in words2 if w not in stop_words}
        
        # 检查是否有共同关键词
        common_words = words1.intersection(words2)
        return len(common_words) > 0
    
    def _build_tree_node_with_children(self, community: Dict[str, Any], parent_child_map: Dict, all_communities: List) -> Dict[str, Any]:
        """
        递归构建带子节点的树形节点。
        
        Args:
            community: 当前社区数据
            parent_child_map: 父子关系映射
            all_communities: 所有社区列表
            
        Returns:
            包含子节点的树形节点
        """
        comm_id = community.get('id', community.get('title', ''))
        
        # 创建基础节点
        node = {
            "name": community.get('title', community.get('name', '未知社区')),
            "size": community.get('size', 0),
            "description": community.get('description', ''),
            "level": community.get('level', 0),
            "id": comm_id,
            "children": []
        }
        
        # 递归添加子节点
        if comm_id in parent_child_map:
            children_ids = parent_child_map[comm_id]['children']
            for child_id in children_ids:
                # 找到子社区的完整数据
                child_community = None
                for comm in all_communities:
                    if comm.get('id', comm.get('title', '')) == child_id:
                        child_community = comm
                        break
                
                if child_community:
                    child_node = self._build_tree_node_with_children(child_community, parent_child_map, all_communities)
                    node["children"].append(child_node)
        
        return node
    
    def _create_tree_node(self, community: Dict[str, Any], level: int) -> Dict[str, Any]:
        """
        创建简单的树形节点（向后兼容）。
        
        Args:
            community: 社区数据
            level: 层级
            
        Returns:
            树形节点字典
        """
        return {
            "name": community.get('title', community.get('name', '未知社区')),
            "size": community.get('size', 0),
            "description": community.get('description', ''),
            "level": level,
            "id": community.get('id', ''),
            "children": []
        }
    
    def _add_children_to_node(self, node: Dict[str, Any], level_map: Dict[int, List], current_level: int):
        """
        为节点添加子节点。
        
        Args:
            node: 当前节点
            level_map: 层级映射
            current_level: 当前层级
        """
        next_level = current_level + 1
        if next_level in level_map:
            # 获取下一层级的社区（这里简化处理，将下一层级的前几个社区作为子节点）
            next_communities = level_map[next_level]
            
            # 限制子节点数量，避免树形图过于复杂
            max_children = 5
            for i, community in enumerate(next_communities[:max_children]):
                child_node = self._create_tree_node(community, next_level)
                
                # 递归添加更深层级的子节点
                if next_level < 3:  # 限制最大深度为3层
                    self._add_children_to_node(child_node, level_map, next_level)
                
                node["children"].append(child_node)
            
            # 如果还有更多子节点，添加一个省略节点
            if len(next_communities) > max_children:
                ellipsis_node = {
                    "name": f"... 还有{len(next_communities) - max_children}个社区",
                    "size": sum(c.get('size', 0) for c in next_communities[max_children:]),
                    "description": "省略的社区",
                    "level": next_level,
                    "children": []
                }
                node["children"].append(ellipsis_node)
    
    def _load_community_tree_from_parquet(self, config: Any = None, project_name: str = "项目") -> Optional[Dict[str, Any]]:
        """
        直接从community_reports.parquet文件读取社区数据并构建树形结构。
        
        Args:
            config: 配置对象，用于获取项目路径
            project_name: 项目名称
            
        Returns:
            树形数据字典
        """
        try:
            import pandas as pd
            import numpy as np
            
            # 确定项目根目录
            if config and hasattr(config, 'root_dir'):
                project_root = config.root_dir
            else:
                # 从当前目录推断项目路径
                current_dir = os.getcwd()
                if '/project/' in current_dir:
                    parts = current_dir.split('/project/')
                    if len(parts) > 1:
                        project_path_parts = parts[1].split('/')
                        if project_path_parts:
                            project_name_from_path = project_path_parts[0]
                            # 回到graphrag根目录
                            graphrag_root = parts[0]
                            project_root = os.path.join(graphrag_root, 'project', project_name_from_path)
                        else:
                            project_root = current_dir
                    else:
                        project_root = current_dir
                else:
                    project_root = current_dir
            
            # 构建parquet文件路径
            parquet_path = os.path.join(project_root, "output", "community_reports.parquet")
            
            self.logger.info(f"尝试从parquet文件读取社区数据: {parquet_path}")
            
            if not os.path.exists(parquet_path):
                self.logger.warning(f"community_reports.parquet文件不存在: {parquet_path}")
                return None
            
            # 读取parquet文件
            df = pd.read_parquet(parquet_path)
            self.logger.info(f"成功读取parquet文件，包含 {len(df)} 行数据")
            self.logger.info(f"parquet文件列名: {list(df.columns)}")
            
            if df.empty:
                self.logger.warning("parquet文件为空")
                return None
            
            # 确保必要的列存在
            if 'community' not in df.columns:
                self.logger.error("parquet文件缺少 'community' 列")
                return None
            
            # 构建社区节点映射
            community_nodes = {}
            
            for _, row in df.iterrows():
                community_id = str(row.get('community', ''))
                title = row.get('title', f'社区 {community_id}')
                size = row.get('size', 0)
                parent_raw = row.get('parent')
                level = row.get('level', 0)
                
                # 处理parent字段，确定父社区
                parent_id = None
                if parent_raw is not None and not pd.isna(parent_raw) and parent_raw != -1:
                    parent_id = str(parent_raw)
                
                # 处理children字段（作为补充验证）
                children_raw = row.get('children', [])
                children_ids = []
                
                if isinstance(children_raw, (list, tuple)):
                    children_ids = [str(child_id) for child_id in children_raw if child_id]
                elif hasattr(children_raw, 'tolist'):  # numpy array
                    children_ids = [str(child_id) for child_id in children_raw.tolist() if child_id]
                elif children_raw and str(children_raw) != 'nan':
                    # 单个值或字符串
                    children_ids = [str(children_raw)]
                
                community_nodes[community_id] = {
                    'id': community_id,
                    'name': title,
                    'size': size,
                    'level': level,
                    'parent_id': parent_id,
                    'children_ids': children_ids,  # 从children字段获取
                    'children': []  # 将在后续步骤中填充
                }
                
                self.logger.debug(f"处理社区 {community_id}: {title}, 父社区: {parent_id}, 子社区: {children_ids}")
            
            # 建立父子关系 - 基于parent字段
            for community_id, node in community_nodes.items():
                parent_id = node['parent_id']
                if parent_id and parent_id in community_nodes:
                    # 将当前节点添加为父节点的子节点
                    parent_node = community_nodes[parent_id]
                    parent_node['children'].append({
                        'name': node['name'],
                        'size': node['size'],
                        'id': node['id'],
                        'level': node['level'],
                        'children': []  # 递归会在后续处理
                    })
                    
            # 同时验证children字段的一致性
            for node in community_nodes.values():
                for child_id in node['children_ids']:
                    if child_id in community_nodes:
                        child_node = community_nodes[child_id]
                        # 检查是否已经通过parent字段建立了关系
                        existing_child = any(c['id'] == child_id for c in node['children'])
                        if not existing_child:
                            node['children'].append({
                                'name': child_node['name'],
                                'size': child_node['size'],
                                'id': child_node['id'],
                                'level': child_node.get('level', 0),
                                'children': []  # 递归会在后续处理
                            })
            
            # 递归填充所有子节点
            def fill_children_recursive(node_data, all_nodes):
                """递归填充子节点的完整数据"""
                for i, child in enumerate(node_data['children']):
                    child_id = child['id']
                    if child_id in all_nodes:
                        original_child = all_nodes[child_id]
                        # 递归填充子节点的子节点
                        child['children'] = []
                        for grandchild_id in original_child['children_ids']:
                            if grandchild_id in all_nodes:
                                grandchild = all_nodes[grandchild_id]
                                child['children'].append({
                                    'name': grandchild['name'],
                                    'size': grandchild['size'],
                                    'id': grandchild['id'],
                                    'children': []
                                })
                        # 继续递归
                        fill_children_recursive(child, all_nodes)
            
            # 找到根节点（parent为None或-1的社区）
            root_candidates = []
            for community_id, node in community_nodes.items():
                if node['parent_id'] is None:  # parent为None或-1表示根节点
                    root_candidates.append(node)
            
            self.logger.info(f"找到 {len(root_candidates)} 个根节点候选")
            
            if not root_candidates:
                self.logger.warning("未找到根节点，使用第一个社区作为根节点")
                # 如果没有找到根节点，使用第一个社区
                if community_nodes:
                    first_node = list(community_nodes.values())[0]
                    root_candidates = [first_node]
                else:
                    return None
            
            # 构建最终的树形结构
            if len(root_candidates) == 1:
                # 单根节点
                root_node = root_candidates[0]
                fill_children_recursive(root_node, community_nodes)
                
                tree_data = {
                    'name': root_node['name'],
                    'size': root_node['size'],
                    'id': root_node['id'],
                    'children': root_node['children']
                }
            else:
                # 多根节点，创建虚拟根节点
                virtual_root_children = []
                for root_candidate in root_candidates:
                    fill_children_recursive(root_candidate, community_nodes)
                    virtual_root_children.append({
                        'name': root_candidate['name'],
                        'size': root_candidate['size'],
                        'id': root_candidate['id'],
                        'children': root_candidate['children']
                    })
                
                tree_data = {
                    'name': f"{project_name} 社区结构",
                    'size': sum(node['size'] for node in root_candidates),
                    'id': 'virtual_root',
                    'children': virtual_root_children
                }
            
            self.logger.info(f"成功构建树形结构，根节点: {tree_data.get('name')}, 子节点数: {len(tree_data.get('children', []))}")
            return tree_data
            
        except Exception as e:
            self.logger.error(f"从parquet文件加载社区树形结构失败: {str(e)}")
            return None
    
    def _debug_tree_structure(self, tree_data: Dict[str, Any], max_depth: int = 3) -> str:
        """
        生成树形结构的调试信息字符串。
        
        Args:
            tree_data: 树形数据
            max_depth: 最大显示深度
            
        Returns:
            调试信息字符串
        """
        if not tree_data:
            return "空树形数据"
        
        def _format_node(node, depth=0, prefix=""):
            if depth > max_depth:
                return ""
            
            lines = []
            name = node.get('name', '未知')
            size = node.get('size', 0)
            children = node.get('children', [])
            
            lines.append(f"{prefix}{name} (大小: {size}, 子节点: {len(children)})")
            
            if depth < max_depth:
                for i, child in enumerate(children):
                    is_last = i == len(children) - 1
                    child_prefix = prefix + ("    " if is_last else "│   ")
                    lines.append(_format_node(child, depth + 1, child_prefix))
            
            return "\n".join(filter(None, lines))
        
        return _format_node(tree_data)
