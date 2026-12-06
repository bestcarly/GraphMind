"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件实现智能实体解析器，用于识别和合并一物多名的实体。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import logging
from typing import Any, Dict, List, Tuple
from dataclasses import dataclass
import pandas as pd

from azathoth.index.operations.entity_resolution.similarity.attribute_matcher import (
    AttributeSimilarityMatcher,
    AttributeSimilarityConfig,
)
from azathoth.index.operations.entity_resolution.similarity.structural_matcher import (
    GraphStructuralMatcher,
    GraphStructuralConfig,
)
from azathoth.index.operations.entity_resolution.similarity.llm_matcher import (
    LLMEntityMatcher,
    LLMSimilarityConfig,
)

logger = logging.getLogger(__name__)


@dataclass
class EntityResolutionConfig:
    """实体解析配置"""
    enabled: bool = True
    similarity_threshold: float = 0.5  # 降低阈值用于测试
    
    # 各维度权重 (经过真实数据测试优化后的权重配置)
    attribute_weight: float = 0.05  # 模糊匹配权重降低，避免成为"搅屎棍"
    structural_weight: float = 0.15  # 图结构相似度权重
    llm_weight: float = 0.80        # LLM语义理解占主导地位
    
    # 强制要求
    require_same_entity_type: bool = True  # 实体类型必须一致
    
    # 性能参数
    max_candidates: int = 100
    batch_size: int = 50
    
    # 属性相似度配置
    attribute_config: AttributeSimilarityConfig | None = None
    
    # 图结构相似度配置
    structural_config: GraphStructuralConfig | None = None
    
    # LLM相似度配置
    llm_config: LLMSimilarityConfig | None = None


@dataclass
class EntityMatch:
    """实体匹配结果"""
    entity1: Dict[str, Any]
    entity2: Dict[str, Any]
    similarity_score: float
    similarity_details: Dict[str, float]


class EntityResolver:
    """智能实体解析器"""
    
    def __init__(self, config: EntityResolutionConfig | None = None):
        """初始化实体解析器
        
        Args:
            config: 实体解析配置
        """
        self.config = config or EntityResolutionConfig()
        
        # 初始化各种相似度匹配器 (移除文本匹配器)
        self.attribute_matcher = AttributeSimilarityMatcher(
            self.config.attribute_config or AttributeSimilarityConfig()
        )
        self.structural_matcher = GraphStructuralMatcher(
            self.config.structural_config or GraphStructuralConfig()
        )
        self.llm_matcher = LLMEntityMatcher(
            self.config.llm_config or LLMSimilarityConfig()
        )
        
        logger.info("EntityResolver initialized with config: %s", self.config)
        
    def calculate_comprehensive_similarity(
        self,
        entity1: Dict[str, Any],
        entity2: Dict[str, Any],
        entities_df: pd.DataFrame | None = None,
        relationships_df: pd.DataFrame | None = None
    ) -> Dict[str, float]:
        """计算两个实体间的综合相似度
        
        Args:
            entity1: 实体1数据
            entity2: 实体2数据
            
        Returns:
            包含各维度相似度和综合相似度的字典
        """
        try:
            # 强制检查：实体类型必须一致
            if self.config.require_same_entity_type:
                type1 = entity1.get('type', '').upper()
                type2 = entity2.get('type', '').upper()
                if type1 != type2:
                    return {
                        "attribute": 0.0,
                        "structural": 0.0,
                        "llm": 0.0,
                        "overall": 0.0,
                        "attribute_details": {},
                        "structural_details": {},
                        "llm_details": {},
                        "type_mismatch": True,
                        "type1": type1,
                        "type2": type2
                    }
            
            # 1. 属性相似度
            attr_sim = self.attribute_matcher.calculate_similarity(entity1, entity2)
            
            # 2. 图结构相似度
            struct_sim = self.structural_matcher.calculate_structural_similarity(
                entity1, entity2, entities_df, relationships_df
            )
            
            # 3. LLM相似度 (继承了文本相似度的功能和权重)
            llm_sim = self.llm_matcher.calculate_similarity(entity1, entity2)
            
            # 加权计算综合相似度 (移除文本相似度)
            overall_similarity = (
                attr_sim["overall"] * self.config.attribute_weight +
                struct_sim["overall"] * self.config.structural_weight +
                llm_sim["overall"] * self.config.llm_weight
            )
            
            return {
                "attribute": attr_sim["overall"],
                "structural": struct_sim["overall"],
                "llm": llm_sim["overall"],
                "overall": overall_similarity,
                "attribute_details": attr_sim,
                "structural_details": struct_sim,
                "llm_details": llm_sim,
                "type_mismatch": False
            }
            
        except Exception as e:
            logger.warning(f"计算综合相似度时出错: {e}")
            return {
                "attribute": 0.0,
                "structural": 0.0,
                "llm": 0.0,
                "overall": 0.0,
                "attribute_details": {},
                "structural_details": {},
                "llm_details": {},
                "type_mismatch": False
            }
            
    def find_entity_matches(
        self,
        entities_df: pd.DataFrame,
        relationships_df: pd.DataFrame | None = None,
        threshold: float | None = None
    ) -> List[EntityMatch]:
        """查找实体匹配（按类型分组优化）
        
        Args:
            entities_df: 实体DataFrame
            relationships_df: 关系DataFrame（用于结构分析）
            threshold: 相似度阈值，默认使用配置中的值
            
        Returns:
            实体匹配结果列表
        """
        if not self.config.enabled:
            logger.info("Entity resolution is disabled")
            return []
            
        threshold = threshold or self.config.similarity_threshold
        matches = []
        
        logger.info(f"开始实体匹配，共{len(entities_df)}个实体，阈值={threshold}")
        
        # 按实体类型分组，只在同类型内比较
        type_groups = entities_df.groupby('type')
        
        for entity_type, group_entities in type_groups:
            if len(group_entities) < 2:
                continue  # 单个实体无需比较
                
            logger.info(f"处理 {entity_type} 类型实体: {len(group_entities)} 个")
            
            # 转换为字典列表
            entities = group_entities.to_dict('records')
            
            # 组内两两比较
            for i, entity1 in enumerate(entities):
                # 限制候选数量以提高性能
                candidates = entities[i+1:i+1+self.config.max_candidates]
                
                for entity2 in candidates:
                    similarity = self.calculate_comprehensive_similarity(
                        entity1, entity2, entities_df, relationships_df
                    )
                    
                    if similarity["overall"] >= threshold:
                        match = EntityMatch(
                            entity1=entity1,
                            entity2=entity2,
                            similarity_score=similarity["overall"],
                            similarity_details=similarity
                        )
                        matches.append(match)
                        
        logger.info(f"找到{len(matches)}个潜在匹配")
        return matches
        
    def merge_matched_entities(
        self,
        entities_df: pd.DataFrame,
        matches: List[EntityMatch]
    ) -> pd.DataFrame:
        """合并匹配的实体
        
        Args:
            entities_df: 原始实体DataFrame
            matches: 实体匹配结果列表
            
        Returns:
            合并后的实体DataFrame
        """
        if not matches:
            return entities_df
            
        logger.info(f"开始合并{len(matches)}个匹配")
        
        # 构建实体合并映射
        merge_groups = self._build_merge_groups(matches)
        
        # 执行合并
        merged_entities = []
        processed_titles = set()
        
        for group in merge_groups:
            if not group:
                continue
                
            # 选择主实体 (通常是第一个)
            primary_entity = group[0]
            
            # 检查是否已处理
            if primary_entity['title'] in processed_titles:
                continue
                
            # 合并描述
            all_descriptions = []
            all_text_units = []
            
            for entity in group:
                processed_titles.add(entity['title'])
                
                if entity.get('description'):
                    if isinstance(entity['description'], list):
                        all_descriptions.extend(entity['description'])
                    else:
                        all_descriptions.append(entity['description'])
                        
                text_units = entity.get('text_unit_ids')
                if text_units is not None and len(text_units) > 0:
                    all_text_units.extend(text_units)
                    
            # 创建合并后的实体
            merged_entity = primary_entity.copy()
            merged_entity['description'] = all_descriptions
            merged_entity['text_unit_ids'] = list(set(all_text_units))
            merged_entity['frequency'] = len(merged_entity['text_unit_ids'])
            
            merged_entities.append(merged_entity)
            
        # 添加未匹配的实体
        original_entities = entities_df.to_dict('records')
        for entity in original_entities:
            if entity['title'] not in processed_titles:
                merged_entities.append(entity)
                
        logger.info(f"合并完成，从{len(original_entities)}个实体合并为{len(merged_entities)}个实体")
        
        return pd.DataFrame(merged_entities)
        
    def _build_merge_groups(self, matches: List[EntityMatch]) -> List[List[Dict[str, Any]]]:
        """构建合并分组，使用标准并查集算法
        
        Args:
            matches: 实体匹配结果列表
            
        Returns:
            实体合并分组列表
        """
        from collections import defaultdict
        
        # 收集所有实体
        all_entities = {}
        for match in matches:
            all_entities[match.entity1['title']] = match.entity1
            all_entities[match.entity2['title']] = match.entity2
        
        if not all_entities:
            return []
        
        # 标准并查集实现
        parent = {title: title for title in all_entities.keys()}
        rank = {title: 0 for title in all_entities.keys()}
        
        def find(x):
            """查找根节点（路径压缩）"""
            if parent[x] != x:
                parent[x] = find(parent[x])
            return parent[x]
        
        def union(x, y):
            """合并两个集合（按秩合并）"""
            px, py = find(x), find(y)
            if px == py:
                return
            if rank[px] < rank[py]:
                px, py = py, px
            parent[py] = px
            if rank[px] == rank[py]:
                rank[px] += 1
        
        # 合并相似实体
        for match in matches:
            union(match.entity1['title'], match.entity2['title'])
        
        # 构建合并组
        groups = defaultdict(list)
        for title in all_entities.keys():
            root = find(title)
            groups[root].append(all_entities[title])
        
        # 只返回需要合并的组（大小>1）
        return [group for group in groups.values() if len(group) > 1]


def resolve_entities(
    entities_df: pd.DataFrame,
    relationships_df: pd.DataFrame | None = None,
    config: EntityResolutionConfig | None = None
) -> pd.DataFrame:
    """解析和合并相似实体
    
    Args:
        entities_df: 实体DataFrame
        relationships_df: 关系DataFrame（用于结构分析）
        config: 实体解析配置
        
    Returns:
        合并后的实体DataFrame
    """
    resolver = EntityResolver(config)
    
    # 查找匹配
    matches = resolver.find_entity_matches(entities_df, relationships_df)
    
    # 合并实体
    return resolver.merge_matched_entities(entities_df, matches) 