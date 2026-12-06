"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本文件实现基于LLM的实体相似度计算功能，集成阿里云text-embedding-v3模型。

作者: yanguangshun
最后修改时间: 2025-09-07
"""

import logging
import os
import json
import numpy as np
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
import requests
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


@dataclass
class LLMSimilarityConfig:
    """LLM相似度计算配置"""
    api_key: str = field(default_factory=lambda: os.getenv("TONGYI_API_KEY", ""), repr=False)
    model_name: str = "text-embedding-v3"
    api_url: str = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding"
    max_input_length: int = 2048
    similarity_threshold: float = 0.7
    fallback_to_simple: bool = True  # API失败时是否回退到简单匹配
    cache_embeddings: bool = True  # 是否缓存embedding结果


class LLMEntityMatcher:
    """基于LLM的实体相似度匹配器"""
    
    def __init__(self, config: LLMSimilarityConfig | None = None):
        """初始化LLM实体匹配器
        
        Args:
            config: LLM相似度计算配置
        """
        self.config = config or LLMSimilarityConfig()
        self._embedding_cache = {} if self.config.cache_embeddings else None
        
    def _prepare_entity_text(self, entity_data: Dict[str, Any]) -> str:
        """准备实体文本用于embedding
        
        Args:
            entity_data: 实体数据
            
        Returns:
            用于embedding的文本
        """
        text_parts = []
        
        # 实体名称
        title = entity_data.get('title', '')
        if title:
            text_parts.append(f"实体名称: {title}")
            
        # 实体类型
        entity_type = entity_data.get('type', '')
        if entity_type:
            text_parts.append(f"类型: {entity_type}")
            
        # 描述信息
        descriptions = entity_data.get('description', [])
        if descriptions:
            if isinstance(descriptions, list):
                desc_text = ' '.join(descriptions)
            else:
                desc_text = str(descriptions)
            text_parts.append(f"描述: {desc_text}")
            
        # 组合文本
        combined_text = ' | '.join(text_parts)
        
        # 截断过长的文本
        if len(combined_text) > self.config.max_input_length:
            combined_text = combined_text[:self.config.max_input_length]
            
        return combined_text
        
    def _get_embedding(self, text: str) -> Optional[List[float]]:
        """获取文本的embedding向量
        
        Args:
            text: 输入文本
            
        Returns:
            embedding向量，失败时返回None
        """
        if not self.config.api_key:
            return None

        # 检查缓存
        if self._embedding_cache and text in self._embedding_cache:
            return self._embedding_cache[text]
            
        try:
            headers = {
                'Authorization': f'Bearer {self.config.api_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                "model": self.config.model_name,
                "input": {
                    "texts": [text]
                },
                "parameters": {
                    "text_type": "document"
                }
            }
            
            response = requests.post(
                self.config.api_url,
                headers=headers,
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'output' in result and 'embeddings' in result['output']:
                    embeddings = result['output']['embeddings']
                    if embeddings and len(embeddings) > 0:
                        embedding = embeddings[0]['embedding']
                        
                        # 缓存结果
                        if self._embedding_cache:
                            self._embedding_cache[text] = embedding
                            
                        return embedding
                        
            logger.warning(f"获取embedding失败: {response.status_code}, {response.text}")
            return None
            
        except Exception as e:
            logger.warning(f"调用阿里云embedding API时出错: {e}")
            return None
            
    def _calculate_embedding_similarity(
        self, 
        embedding1: List[float], 
        embedding2: List[float]
    ) -> float:
        """计算两个embedding向量的余弦相似度
        
        Args:
            embedding1: 向量1
            embedding2: 向量2
            
        Returns:
            余弦相似度 (0-1)
        """
        try:
            # 转换为numpy数组
            vec1 = np.array(embedding1).reshape(1, -1)
            vec2 = np.array(embedding2).reshape(1, -1)
            
            # 计算余弦相似度
            similarity = cosine_similarity(vec1, vec2)[0][0]
            
            # 将结果从[-1, 1]映射到[0, 1]
            normalized_similarity = (similarity + 1) / 2
            
            return max(0.0, min(1.0, normalized_similarity))
            
        except Exception as e:
            logger.warning(f"计算embedding相似度时出错: {e}")
            return 0.0
            
    def _calculate_simple_similarity(
        self, 
        entity1_data: Dict[str, Any], 
        entity2_data: Dict[str, Any]
    ) -> float:
        """简单的词汇重叠相似度计算（作为fallback）
        
        Args:
            entity1_data: 实体1数据
            entity2_data: 实体2数据
            
        Returns:
            简单相似度 (0-1)
        """
        try:
            text1 = self._prepare_entity_text(entity1_data)
            text2 = self._prepare_entity_text(entity2_data)
            
            # 分词并转小写
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            
            if not words1 and not words2:
                return 1.0
            if not words1 or not words2:
                return 0.0
                
            # 计算Jaccard相似度
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            
            return intersection / union if union > 0 else 0.0
            
        except Exception:
            return 0.0
            
    def calculate_similarity(
        self, 
        entity1_data: Dict[str, Any], 
        entity2_data: Dict[str, Any]
    ) -> Dict[str, float]:
        """计算两个实体间的LLM相似度
        
        Args:
            entity1_data: 实体1数据
            entity2_data: 实体2数据
            
        Returns:
            包含各维度相似度和综合相似度的字典
        """
        try:
            # 准备文本
            text1 = self._prepare_entity_text(entity1_data)
            text2 = self._prepare_entity_text(entity2_data)
            
            # 获取embedding向量
            embedding1 = self._get_embedding(text1)
            embedding2 = self._get_embedding(text2)
            
            embedding_similarity = 0.0
            simple_similarity = 0.0
            method_used = "none"
            
            # 优先使用embedding相似度
            if embedding1 and embedding2:
                embedding_similarity = self._calculate_embedding_similarity(embedding1, embedding2)
                method_used = "embedding"
                overall_similarity = embedding_similarity
            elif self.config.fallback_to_simple:
                # 回退到简单相似度
                simple_similarity = self._calculate_simple_similarity(entity1_data, entity2_data)
                method_used = "simple"
                overall_similarity = simple_similarity
            else:
                overall_similarity = 0.0
                
            return {
                "embedding": embedding_similarity,
                "simple": simple_similarity,
                "method_used": method_used,
                "overall": overall_similarity,
                "text1": text1,
                "text2": text2
            }
            
        except Exception as e:
            logger.warning(f"计算LLM相似度时出错: {e}")
            return {
                "embedding": 0.0,
                "simple": 0.0,
                "method_used": "error",
                "overall": 0.0,
                "text1": "",
                "text2": ""
            }
            
    def batch_calculate_similarity(
        self,
        entities: List[Dict[str, Any]]
    ) -> Dict[tuple, float]:
        """批量计算实体间的LLM相似度
        
        Args:
            entities: 实体列表
            
        Returns:
            实体对及其相似度的字典
        """
        similarities = {}
        
        # 批量获取所有embedding
        texts = [self._prepare_entity_text(entity) for entity in entities]
        embeddings = {}
        
        for i, text in enumerate(texts):
            embedding = self._get_embedding(text)
            if embedding:
                embeddings[i] = embedding
                
        # 计算两两相似度
        for i in range(len(entities)):
            for j in range(i + 1, len(entities)):
                if i in embeddings and j in embeddings:
                    similarity = self._calculate_embedding_similarity(
                        embeddings[i], embeddings[j]
                    )
                elif self.config.fallback_to_simple:
                    similarity = self._calculate_simple_similarity(
                        entities[i], entities[j]
                    )
                else:
                    similarity = 0.0
                    
                similarities[(i, j)] = similarity
                
        return similarities
        
    def find_similar_entities(
        self,
        target_entity: Dict[str, Any],
        candidate_entities: List[Dict[str, Any]],
        threshold: float | None = None
    ) -> List[tuple[Dict[str, Any], float]]:
        """找到与目标实体相似的候选实体
        
        Args:
            target_entity: 目标实体
            candidate_entities: 候选实体列表
            threshold: 相似度阈值，默认使用配置值
            
        Returns:
            相似实体及其相似度的列表，按相似度降序排列
        """
        if threshold is None:
            threshold = self.config.similarity_threshold
            
        similar_entities = []
        
        for candidate in candidate_entities:
            similarity = self.calculate_similarity(target_entity, candidate)
            score = similarity["overall"]
            
            if score >= threshold:
                similar_entities.append((candidate, score))
                
        # 按相似度降序排序
        similar_entities.sort(key=lambda x: x[1], reverse=True)
        
        return similar_entities
        
    def clear_cache(self):
        """清空embedding缓存"""
        if self._embedding_cache:
            self._embedding_cache.clear()
            logger.info("已清空embedding缓存")
            
    def get_cache_size(self) -> int:
        """获取缓存大小"""
        return len(self._embedding_cache) if self._embedding_cache else 0 