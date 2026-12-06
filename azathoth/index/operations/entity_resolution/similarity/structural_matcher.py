"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件实现基于图结构的实体相似度计算功能，将实体视为子图节点进行结构分析。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import logging
from typing import Any, Dict, List, Set, Tuple
from dataclasses import dataclass
from collections import defaultdict, Counter
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class GraphStructuralConfig:
    """图结构相似度计算配置"""
    neighbor_weight: float = 0.6  # 邻居实体相似度权重 (提升)
    relation_pattern_weight: float = 0.4  # 关系模式权重 (提升)
    cooccurrence_weight: float = 0.0  # 共现模式权重 (移除)
    path_similarity_weight: float = 0.0  # 路径相似度权重 (移除)
    max_neighbor_depth: int = 2  # 最大邻居深度
    min_common_neighbors: int = 1  # 最小共同邻居数


class GraphStructuralMatcher:
    """基于图结构的实体相似度匹配器"""
    
    def __init__(self, config: GraphStructuralConfig | None = None):
        """初始化图结构匹配器
        
        Args:
            config: 图结构相似度计算配置
        """
        self.config = config or GraphStructuralConfig()
        self._entity_graph = None
        self._relationship_cache = {}
        
    def build_entity_graph(
        self, 
        entities_df: pd.DataFrame, 
        relationships_df: pd.DataFrame
    ) -> None:
        """构建实体关系图
        
        Args:
            entities_df: 实体DataFrame
            relationships_df: 关系DataFrame
        """
        self._entity_graph = defaultdict(lambda: {
            'neighbors': defaultdict(list),  # 邻居实体及关系类型
            'relations': defaultdict(int),   # 关系类型统计
            'cooccurrences': defaultdict(int)  # 共现统计
        })
        
        # 构建邻接表
        for _, rel in relationships_df.iterrows():
            source = rel.get('source', '')
            target = rel.get('target', '')
            rel_type = rel.get('type', 'RELATED')
            
            if source and target:
                # 双向关系
                self._entity_graph[source]['neighbors'][target].append(rel_type)
                self._entity_graph[target]['neighbors'][source].append(rel_type)
                
                # 关系类型统计
                self._entity_graph[source]['relations'][rel_type] += 1
                self._entity_graph[target]['relations'][rel_type] += 1
                
        # 计算共现模式
        self._calculate_cooccurrence_patterns(entities_df)
        
        logger.info(f"构建实体图完成，包含 {len(self._entity_graph)} 个实体节点")
        
    def _calculate_cooccurrence_patterns(self, entities_df: pd.DataFrame) -> None:
        """计算实体共现模式
        
        Args:
            entities_df: 实体DataFrame
        """
        # 基于text_unit_ids计算共现
        entity_to_units = {}
        for _, entity in entities_df.iterrows():
            title = entity.get('title', '')
            units = entity.get('text_unit_ids', [])
            
            # 处理可能的数组或列表格式
            if title and units is not None:
                if isinstance(units, (list, tuple)):
                    units_set = set(units)
                elif isinstance(units, str):
                    # 如果是字符串，尝试解析为列表
                    try:
                        import ast
                        units_list = ast.literal_eval(units)
                        units_set = set(units_list) if isinstance(units_list, list) else set()
                    except:
                        units_set = set()
                else:
                    units_set = set()
                    
                if units_set:
                    entity_to_units[title] = units_set
                
        # 计算两两共现
        entities = list(entity_to_units.keys())
        for i, entity1 in enumerate(entities):
            for entity2 in entities[i+1:]:
                units1 = entity_to_units[entity1]
                units2 = entity_to_units[entity2]
                
                common_units = len(units1 & units2)
                if common_units > 0:
                    self._entity_graph[entity1]['cooccurrences'][entity2] = common_units
                    self._entity_graph[entity2]['cooccurrences'][entity1] = common_units
                    
    def calculate_neighbor_similarity(
        self, 
        entity1: str, 
        entity2: str
    ) -> float:
        """计算邻居实体相似度
        
        Args:
            entity1: 实体1名称
            entity2: 实体2名称
            
        Returns:
            邻居相似度 (0-1)
        """
        if not self._entity_graph:
            return 0.0
            
        neighbors1 = set(self._entity_graph[entity1]['neighbors'].keys())
        neighbors2 = set(self._entity_graph[entity2]['neighbors'].keys())
        
        # 排除自身
        neighbors1.discard(entity2)
        neighbors2.discard(entity1)
        
        if not neighbors1 and not neighbors2:
            return 1.0  # 都没有邻居
        if not neighbors1 or not neighbors2:
            return 0.0  # 一个有邻居一个没有
            
        # 计算Jaccard相似度
        intersection = len(neighbors1 & neighbors2)
        union = len(neighbors1 | neighbors2)
        
        if union == 0:
            return 1.0
            
        jaccard = intersection / union
        
        # 考虑邻居数量的相似性
        count_ratio = min(len(neighbors1), len(neighbors2)) / max(len(neighbors1), len(neighbors2))
        
        # 加权平均
        return jaccard * 0.7 + count_ratio * 0.3
        
    def calculate_relation_pattern_similarity(
        self, 
        entity1: str, 
        entity2: str
    ) -> float:
        """计算关系模式相似度
        
        Args:
            entity1: 实体1名称
            entity2: 实体2名称
            
        Returns:
            关系模式相似度 (0-1)
        """
        if not self._entity_graph:
            return 0.0
            
        relations1 = self._entity_graph[entity1]['relations']
        relations2 = self._entity_graph[entity2]['relations']
        
        if not relations1 and not relations2:
            return 1.0
        if not relations1 or not relations2:
            return 0.0
            
        # 计算关系类型的相似度
        all_relation_types = set(relations1.keys()) | set(relations2.keys())
        
        similarities = []
        for rel_type in all_relation_types:
            count1 = relations1.get(rel_type, 0)
            count2 = relations2.get(rel_type, 0)
            
            if count1 == 0 and count2 == 0:
                continue
            elif count1 == 0 or count2 == 0:
                similarities.append(0.0)
            else:
                # 使用比率相似度
                ratio = min(count1, count2) / max(count1, count2)
                similarities.append(ratio)
                
        return sum(similarities) / len(similarities) if similarities else 0.0
        
    def calculate_cooccurrence_similarity(
        self, 
        entity1: str, 
        entity2: str
    ) -> float:
        """计算共现模式相似度
        
        Args:
            entity1: 实体1名称
            entity2: 实体2名称
            
        Returns:
            共现相似度 (0-1)
        """
        if not self._entity_graph:
            return 0.0
            
        cooccur1 = self._entity_graph[entity1]['cooccurrences']
        cooccur2 = self._entity_graph[entity2]['cooccurrences']
        
        # 直接共现
        direct_cooccur = cooccur1.get(entity2, 0) + cooccur2.get(entity1, 0)
        if direct_cooccur > 0:
            return min(1.0, direct_cooccur / 5.0)  # 归一化到0-1
            
        # 间接共现（共同出现的实体）
        entities1 = set(cooccur1.keys())
        entities2 = set(cooccur2.keys())
        
        if not entities1 and not entities2:
            return 0.5  # 都没有共现信息
        if not entities1 or not entities2:
            return 0.0
            
        common_entities = entities1 & entities2
        if not common_entities:
            return 0.0
            
        # 计算间接共现强度
        indirect_score = 0.0
        for entity in common_entities:
            score1 = cooccur1[entity]
            score2 = cooccur2[entity]
            indirect_score += min(score1, score2)
            
        # 归一化
        max_possible = len(common_entities) * 5
        return min(1.0, indirect_score / max_possible) * 0.5  # 间接共现权重较低
        
    def calculate_path_similarity(
        self, 
        entity1: str, 
        entity2: str
    ) -> float:
        """计算路径相似度
        
        Args:
            entity1: 实体1名称
            entity2: 实体2名称
            
        Returns:
            路径相似度 (0-1)
        """
        if not self._entity_graph:
            return 0.0
            
        # 简化版本：基于最短路径长度
        try:
            path_length = self._find_shortest_path_length(entity1, entity2)
            if path_length == -1:  # 无连通路径
                return 0.0
            elif path_length == 1:  # 直接相邻
                return 1.0
            elif path_length <= 3:  # 短路径
                return 1.0 / path_length
            else:  # 长路径
                return 0.1
                
        except Exception:
            return 0.0
            
    def _find_shortest_path_length(self, start: str, end: str) -> int:
        """查找最短路径长度（BFS）
        
        Args:
            start: 起始实体
            end: 目标实体
            
        Returns:
            最短路径长度，-1表示无路径
        """
        if start == end:
            return 0
            
        visited = {start}
        queue = [(start, 0)]
        
        while queue:
            current, depth = queue.pop(0)
            
            if depth >= 4:  # 限制搜索深度
                break
                
            neighbors = self._entity_graph[current]['neighbors']
            for neighbor in neighbors:
                if neighbor == end:
                    return depth + 1
                    
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, depth + 1))
                    
        return -1
        
    def calculate_structural_similarity(
        self, 
        entity1_data: Dict[str, Any], 
        entity2_data: Dict[str, Any],
        entities_df: pd.DataFrame | None = None,
        relationships_df: pd.DataFrame | None = None
    ) -> Dict[str, float]:
        """计算结构相似度
        
        Args:
            entity1_data: 实体1数据
            entity2_data: 实体2数据
            entities_df: 实体DataFrame（用于构建图）
            relationships_df: 关系DataFrame（用于构建图）
            
        Returns:
            包含各维度相似度和综合相似度的字典
        """
        entity1_name = entity1_data.get('title', '')
        entity2_name = entity2_data.get('title', '')
        
        if not entity1_name or not entity2_name:
            return {
                "neighbor": 0.0,
                "relation_pattern": 0.0,
                "cooccurrence": 0.0,
                "path": 0.0,
                "overall": 0.0
            }
            
        # 如果图还未构建，先构建
        if self._entity_graph is None and entities_df is not None and relationships_df is not None:
            self.build_entity_graph(entities_df, relationships_df)
            
        try:
            neighbor_sim = self.calculate_neighbor_similarity(entity1_name, entity2_name)
            relation_sim = self.calculate_relation_pattern_similarity(entity1_name, entity2_name)
            cooccur_sim = self.calculate_cooccurrence_similarity(entity1_name, entity2_name)
            path_sim = self.calculate_path_similarity(entity1_name, entity2_name)
            
            # 加权计算综合相似度
            overall_similarity = (
                neighbor_sim * self.config.neighbor_weight +
                relation_sim * self.config.relation_pattern_weight +
                cooccur_sim * self.config.cooccurrence_weight +
                path_sim * self.config.path_similarity_weight
            )
            
            return {
                "neighbor": neighbor_sim,
                "relation_pattern": relation_sim,
                "cooccurrence": cooccur_sim,
                "path": path_sim,
                "overall": overall_similarity
            }
            
        except Exception as e:
            logger.warning(f"计算结构相似度时出错: {e}")
            return {
                "neighbor": 0.0,
                "relation_pattern": 0.0,
                "cooccurrence": 0.0,
                "path": 0.0,
                "overall": 0.0
            }
            
    def find_similar_entities(
        self,
        target_entity: Dict[str, Any],
        candidate_entities: List[Dict[str, Any]],
        threshold: float = 0.7
    ) -> List[Tuple[Dict[str, Any], float]]:
        """找到结构相似的实体
        
        Args:
            target_entity: 目标实体数据
            candidate_entities: 候选实体数据列表
            threshold: 相似度阈值
            
        Returns:
            相似实体及其相似度的列表，按相似度降序排列
        """
        similar_entities = []
        
        for candidate in candidate_entities:
            similarity = self.calculate_structural_similarity(target_entity, candidate)
            score = similarity["overall"]
            
            if score >= threshold:
                similar_entities.append((candidate, score))
                
        # 按相似度降序排序
        similar_entities.sort(key=lambda x: x[1], reverse=True)
        
        return similar_entities 