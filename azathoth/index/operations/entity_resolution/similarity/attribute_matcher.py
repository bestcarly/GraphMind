"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现基于属性的实体相似度计算，专注于模糊匹配和覆盖度分析。

作者: yanguangshun
最后修改时间: 2025-12-23
"""

import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any, Dict

logger = logging.getLogger(__name__)


@dataclass
class AttributeSimilarityConfig:
    """属性相似度计算配置"""
    
    # 简化为纯模糊匹配 (移除覆盖度和缺失惩罚)
    fuzzy_match_weight: float = 1.0      # 模糊匹配权重 (100%)
    
    # 计算参数
    min_common_attributes: int = 2       # 最小共同属性数
    min_fuzzy_similarity: float = 0.3    # 模糊匹配最小阈值


class AttributeSimilarityMatcher:
    """基于属性的实体相似度匹配器"""
    
    def __init__(self, config: AttributeSimilarityConfig = None):
        self.config = config or AttributeSimilarityConfig()
        
    def calculate_similarity(self, entity1: Dict[str, Any], entity2: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算两个实体的属性相似度
        
        Args:
            entity1: 第一个实体
            entity2: 第二个实体
            
        Returns:
            包含相似度分数和详细信息的字典
        """
        # 提取标准化属性
        attrs1 = self.extract_entity_attributes(entity1)
        attrs2 = self.extract_entity_attributes(entity2)
        
        # 检查共同属性数量
        common_keys = set(attrs1.keys()) & set(attrs2.keys())
        if len(common_keys) < self.config.min_common_attributes:
            return {
                "similarity": 0.0,
                "fuzzy_match": 0.0,
                "overall": 0.0,  # 添加overall键保持一致性
                "common_attributes": len(common_keys),
                "details": "共同属性数量不足"
            }
        
        # 只计算模糊匹配分数 (剔除覆盖度和缺失惩罚)
        fuzzy_match = self.calculate_fuzzy_matches(attrs1, attrs2)
        
        # 属性相似度就是模糊匹配分数
        similarity = fuzzy_match * self.config.fuzzy_match_weight
        
        # 确保相似度在[0, 1]范围内
        similarity = max(0.0, min(1.0, similarity))
        
        return {
            "similarity": similarity,
            "fuzzy_match": fuzzy_match,
            "overall": similarity,  # 添加overall键保持一致性
            "common_attributes": len(common_keys),
            "details": {
                "fuzzy_details": self._get_fuzzy_details(attrs1, attrs2)
            }
        }
    
    def extract_entity_attributes(self, entity: Dict[str, Any]) -> Dict[str, str]:
        """
        提取并标准化实体属性
        
        Args:
            entity: 实体字典
            
        Returns:
            标准化后的属性字典
        """
        attributes = {}
        
        # 提取标题
        if "title" in entity:
            attributes["title"] = str(entity["title"]).strip().lower()
        
        # 提取类型
        if "type" in entity:
            attributes["type"] = str(entity["type"]).strip().upper()
        
        # 提取描述 (合并多个描述)
        if "description" in entity:
            desc = entity["description"]
            if isinstance(desc, list):
                attributes["description"] = " ".join(str(d) for d in desc).strip().lower()
            else:
                attributes["description"] = str(desc).strip().lower()
        
        # 提取频次
        if "frequency" in entity:
            attributes["frequency"] = str(entity["frequency"])
        
        return attributes
    
    def calculate_fuzzy_matches(self, attrs1: Dict[str, str], attrs2: Dict[str, str]) -> float:
        """
        计算模糊匹配分数
        
        重点分析：
        1. title字段的字符串相似度 (权重最高)
        2. description字段的语义相似度 (权重中等)
        3. 其他字段的模糊匹配 (权重较低)
        """
        common_keys = set(attrs1.keys()) & set(attrs2.keys())
        if not common_keys:
            return 0.0
        
        # 不同属性的权重 (description优先策略)
        attribute_weights = {
            "title": 0.2,        # 标题权重降低 (从0.5降到0.2)
            "description": 0.6,  # 描述权重提升 (从0.3提升到0.6)
            "frequency": 0.1,    # 频次权重保持
            "type": 0.1         # 类型权重保持 (实际上type应该完全相同)
        }
        
        weighted_scores = []
        total_weight = 0.0
        
        for key in common_keys:
            value1 = attrs1[key]
            value2 = attrs2[key]
            
            # 计算序列相似度
            similarity = SequenceMatcher(None, value1, value2).ratio()
            
            # 应用权重
            weight = attribute_weights.get(key, 0.1)
            weighted_scores.append(similarity * weight)
            total_weight += weight
        
        # 计算加权平均
        if total_weight > 0:
            return sum(weighted_scores) / total_weight
        else:
            return 0.0
    

    
    def _get_fuzzy_details(self, attrs1: Dict[str, str], attrs2: Dict[str, str]) -> Dict[str, Any]:
        """获取模糊匹配详细信息"""
        details = {}
        common_keys = set(attrs1.keys()) & set(attrs2.keys())
        
        for key in common_keys:
            value1 = attrs1[key]
            value2 = attrs2[key]
            similarity = SequenceMatcher(None, value1, value2).ratio()
            
            details[key] = {
                "value1": value1,
                "value2": value2,
                "similarity": similarity
            }
        
        return details
    
 