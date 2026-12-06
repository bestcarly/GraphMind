"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件实现文本相似度计算功能，支持多种算法融合。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import logging
import re
from typing import Any, Dict, List, Tuple
from difflib import SequenceMatcher
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class TextSimilarityConfig:
    """文本相似度计算配置"""
    edit_distance_weight: float = 0.4
    sequence_matcher_weight: float = 0.3  
    ngram_weight: float = 0.3
    ngram_size: int = 2
    case_sensitive: bool = False
    remove_punctuation: bool = True


class TextSimilarityMatcher:
    """文本相似度匹配器"""
    
    def __init__(self, config: TextSimilarityConfig | None = None):
        """初始化文本相似度匹配器
        
        Args:
            config: 文本相似度计算配置
        """
        self.config = config or TextSimilarityConfig()
        
    def preprocess_text(self, text: str) -> str:
        """预处理文本
        
        Args:
            text: 原始文本
            
        Returns:
            处理后的文本
        """
        if not text:
            return ""
            
        # 移除多余空格
        text = re.sub(r'\s+', ' ', text.strip())
        
        # 移除标点符号
        if self.config.remove_punctuation:
            text = re.sub(r'[^\w\s]', '', text)
            
        # 大小写处理
        if not self.config.case_sensitive:
            text = text.lower()
            
        return text
        
    def edit_distance_similarity(self, text1: str, text2: str) -> float:
        """计算编辑距离相似度 (使用内置算法)
        
        Args:
            text1: 文本1
            text2: 文本2
            
        Returns:
            相似度分数 (0-1)
        """
        if not text1 or not text2:
            return 0.0
            
        text1 = self.preprocess_text(text1)
        text2 = self.preprocess_text(text2)
        
        if text1 == text2:
            return 1.0
            
        max_len = max(len(text1), len(text2))
        if max_len == 0:
            return 1.0
            
        # 使用简单的编辑距离算法
        distance = self._levenshtein_distance(text1, text2)
        return 1.0 - (distance / max_len)
        
    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """计算Levenshtein距离
        
        Args:
            s1: 字符串1
            s2: 字符串2
            
        Returns:
            编辑距离
        """
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        
        return previous_row[-1]
        
    def sequence_similarity(self, text1: str, text2: str) -> float:
        """计算序列相似度
        
        Args:
            text1: 文本1
            text2: 文本2
            
        Returns:
            相似度分数 (0-1)
        """
        if not text1 or not text2:
            return 0.0
            
        text1 = self.preprocess_text(text1)
        text2 = self.preprocess_text(text2)
        
        return SequenceMatcher(None, text1, text2).ratio()
        
    def ngram_similarity(self, text1: str, text2: str) -> float:
        """计算N-gram相似度
        
        Args:
            text1: 文本1
            text2: 文本2
            
        Returns:
            相似度分数 (0-1)
        """
        if not text1 or not text2:
            return 0.0
            
        text1 = self.preprocess_text(text1)
        text2 = self.preprocess_text(text2)
        
        # 生成n-gram
        def get_ngrams(text: str, n: int) -> set:
            if len(text) < n:
                return {text}
            return {text[i:i+n] for i in range(len(text) - n + 1)}
            
        ngrams1 = get_ngrams(text1, self.config.ngram_size)
        ngrams2 = get_ngrams(text2, self.config.ngram_size)
        
        if not ngrams1 and not ngrams2:
            return 1.0
        if not ngrams1 or not ngrams2:
            return 0.0
            
        intersection = len(ngrams1 & ngrams2)
        union = len(ngrams1 | ngrams2)
        
        return intersection / union if union > 0 else 0.0
        
    def calculate_similarity(self, text1: str, text2: str) -> Dict[str, float]:
        """计算综合文本相似度
        
        Args:
            text1: 文本1
            text2: 文本2
            
        Returns:
            包含各维度相似度和综合相似度的字典
        """
        try:
            edit_sim = self.edit_distance_similarity(text1, text2)
            seq_sim = self.sequence_similarity(text1, text2)
            ngram_sim = self.ngram_similarity(text1, text2)
            
            # 加权平均
            weighted_similarity = (
                edit_sim * self.config.edit_distance_weight +
                seq_sim * self.config.sequence_matcher_weight +
                ngram_sim * self.config.ngram_weight
            )
            
            return {
                "edit_distance": edit_sim,
                "sequence_matcher": seq_sim,
                "ngram": ngram_sim,
                "weighted_average": weighted_similarity,
                "overall": weighted_similarity
            }
            
        except Exception as e:
            logger.warning(f"计算文本相似度时出错: {e}")
            return {
                "edit_distance": 0.0,
                "sequence_matcher": 0.0,
                "ngram": 0.0,
                "weighted_average": 0.0,
                "overall": 0.0
            }
            
    def find_similar_entities(
        self, 
        target_entity: str, 
        candidate_entities: List[str],
        threshold: float = 0.7
    ) -> List[Tuple[str, float]]:
        """找到相似的实体
        
        Args:
            target_entity: 目标实体
            candidate_entities: 候选实体列表
            threshold: 相似度阈值
            
        Returns:
            相似实体及其相似度的列表，按相似度降序排列
        """
        similar_entities = []
        
        for candidate in candidate_entities:
            if candidate == target_entity:
                continue
                
            similarity = self.calculate_similarity(target_entity, candidate)
            score = similarity["overall"]
            
            if score >= threshold:
                similar_entities.append((candidate, score))
                
        # 按相似度降序排序
        similar_entities.sort(key=lambda x: x[1], reverse=True)
        
        return similar_entities 