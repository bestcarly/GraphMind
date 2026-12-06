"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供Azathoth模块的API工具函数,包含向量存储管理、上下文数据处理、配置创建等核心功能。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from pathlib import Path
from typing import Any

from azathoth.cache.factory import CacheFactory
from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.config.embeddings import create_collection_name
from azathoth.config.models.cache_config import CacheConfig
from azathoth.config.models.output_config import OutputConfig
from azathoth.data_model.types import TextEmbedder
from azathoth.storage.factory import StorageFactory
from azathoth.storage.pipeline_storage import PipelineStorage
from azathoth.vector_stores.base import (
    BaseVectorStore,
    VectorStoreDocument,
    VectorStoreSearchResult,
)
from azathoth.vector_stores.factory import VectorStoreFactory


class MultiVectorStore(BaseVectorStore):
    """
    多向量存储包装器实现.
    
    该类将多个向量存储实例组合成一个统一的向量存储接口,支持跨索引的搜索操作.
    主要用于处理多个索引的复杂查询场景,提供统一的搜索接口.
    
    Features:
    - 多索引统一管理
    - 跨索引相似性搜索
    - 结果合并和排序
    - ID映射和索引标识
    """

    def __init__(
        self,
        embedding_stores: list[BaseVectorStore],
        index_names: list[str],
    ):
        """
        初始化多向量存储包装器.
        
        Args:
            embedding_stores: 向量存储实例列表
            index_names: 对应的索引名称列表
        """
        self.embedding_stores = embedding_stores
        self.index_names = index_names

    def load_documents(
        self, documents: list[VectorStoreDocument], overwrite: bool = True
    ) -> None:
        """
        加载文档到向量存储.
        
        注意:此方法在当前实现中未实现,因为多向量存储主要用于查询操作.
        
        Args:
            documents: 要加载的文档列表
            overwrite: 是否覆盖现有文档
            
        Raises :
            NotImplementedError: 此方法尚未实现
        """
        msg = "load_documents 方法未实现"
        raise NotImplementedError(msg)

    def connect(self, **kwargs: Any) -> Any:
        """
        连接到向量存储.
        
        注意:此方法在当前实现中未实现,连接在初始化时已完成.
        
        Args:
            **kwargs: 连接参数
            
        Raises:
            NotImplementedError: 此方法尚未实现
        """
        msg = "connect method not implemented"
        raise NotImplementedError(msg)

    def filter_by_id(self, include_ids: list[str] | list[int]) -> Any:
        """
        构建按ID过滤的查询过滤器.
        
        注意:此方法在当前实现中未实现.
        
        Args:
            include_ids: 要包含的ID列表
            
        Raises:
            NotImplementedError: 此方法尚未实现
        """
        msg = "filter_by_id method not implemented"
        raise NotImplementedError(msg)

    def search_by_id(self, id: str) -> VectorStoreDocument:
        """
        根据ID搜索文档.
        
        从复合ID中解析索引名称和文档ID,在对应的向量存储中搜索文档.
        
        Args:
            id (str): 复合ID,格式为"文档ID-索引名称"
            
        Returns:
            VectorStoreDocument: 找到的文档
            
        Raises:
            ValueError: 当指定的索引名称不存在时抛出
        """
        search_index_id = id.split("-")[0]
        search_index_name = id.split("-")[1]
        for index_name, embedding_store in zip(
            self.index_names, self.embedding_stores, strict=False
        ):
            if index_name == search_index_name:
                return embedding_store.search_by_id(search_index_id)
        else:
            message = f"Index {search_index_name} not found."
            raise ValueError(message)

    def similarity_search_by_vector(
        self, query_embedding: list[float], k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        执行基于向量的相似性搜索.
        
        在所有向量存储中执行相似性搜索,合并结果并按相似度排序.
        
        Args:
            query_embedding: 查询向量
            k: 返回结果数量
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 按相似度排序的搜索结果列表
        """
        all_results = []
        for index_name, embedding_store in zip(
            self.index_names, self.embedding_stores, strict=False
        ):
            results = embedding_store.similarity_search_by_vector(
                query_embedding=query_embedding, k=k
            )
            mod_results = []
            for r in results:
                r.document.id = str(r.document.id) + f"-{index_name}"
                mod_results += [r]
            all_results += mod_results
        return sorted(all_results, key=lambda x: x.score, reverse=True)[:k]

    def similarity_search_by_text(
        self, text: str, text_embedder: TextEmbedder, k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        执行基于文本的相似性搜索.
        
        将文本转换为向量后执行相似性搜索.
        
        Args:
            text: 查询文本
            text_embedder: 文本嵌入器
            k: 返回结果数量
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 搜索结果列表
        """
        query_embedding = text_embedder(text)
        if query_embedding:
            return self.similarity_search_by_vector(
                query_embedding=query_embedding, k=k
            )
        return []


def get_embedding_store(
    config_args: dict[str, dict],
    embedding_name: str,
) -> BaseVectorStore:
    """
    获取嵌入描述存储实例.
    
    根据配置参数创建向量存储实例,支持单索引和多索引模式.
    如果只有一个索引,直接返回对应的向量存储；如果有多个索引,返回MultiVectorStore包装器.
    
    Args:
        config_args: 向量存储配置参数字典
        embedding_name: 嵌入名称,用于生成集合名称
        
    Returns:
        BaseVectorStore: 向量存储实例（单索引或多索引包装器）
    """
    num_indexes = len(config_args)
    embedding_stores = []
    index_names = []
    for index, store in config_args.items():
        vector_store_type = store["type"]
        collection_name = create_collection_name(
            store.get("container_name", "default"), embedding_name
        )
        embedding_store = VectorStoreFactory().create_vector_store(
            vector_store_type=vector_store_type,
            kwargs={**store, "collection_name": collection_name},
        )
        embedding_store.connect(**store)
        # 如果只有一个索引,直接返回向量存储实例
        if num_indexes == 1:
            return embedding_store
        embedding_stores.append(embedding_store)
        index_names.append(index)
    return MultiVectorStore(embedding_stores, index_names)


def reformat_context_data(context_data: dict) -> dict:
    """
    重新格式化所有查询响应的上下文数据.
    
    将DataFrame字典重新格式化为列表字典,每个列表条目对应一条记录.
    记录按原始字典键分组,确保标准输出格式的一致性.
    
    Args:
        context_data (dict): 包含DataFrame的上下文数据字典
        
    Returns:
        dict: 重新格式化后的上下文数据,包含reports、entities、relationships、claims、sources等键
        
    Note:
        根据使用的查询算法,context_data可能不包含相同的信息（键）.
        在这种情况下,默认行为是将这些键设置为空列表以保持标准输出格式.
    """
    final_format = {
        "reports": [],
        "entities": [],
        "relationships": [],
        "claims": [],
        "sources": [],
    }
    for key in context_data:
        records = (
            context_data[key].to_dict(orient="records")
            if context_data[key] is not None and not isinstance(context_data[key], dict)
            else context_data[key]
        )
        if len(records) < 1:
            continue
        final_format[key] = records
    return final_format


def update_context_data(
    context_data: Any,
    links: dict[str, Any],
) -> Any:
    """
    使用链接字典更新上下文数据,使其包含索引名称和社区ID.
    
    为上下文数据中的每个条目添加索引名称和索引ID信息,便于追踪数据来源.
    
    Args:
        context_data: 要更新的上下文数据,可以是字符串、DataFrame列表或DataFrame字典
        links: 指向原始DataFrame的链接字典
        
    Returns:
        更新后的上下文数据,包含索引名称和索引ID信息
    """
    updated_context_data = {}
    for key in context_data:
        updated_entry = []
        if key == "reports":
            updated_entry = [
                dict(
                    {k: entry[k] for k in entry},
                    index_name=links["community_reports"][int(entry["id"])][
                        "index_name"
                    ],
                    index_id=links["community_reports"][int(entry["id"])]["id"],
                )
                for entry in context_data[key]
            ]
        if key == "entities":
            updated_entry = [
                dict(
                    {k: entry[k] for k in entry},
                    entity=entry["entity"].split("-")[0],
                    index_name=links["entities"][int(entry["id"])]["index_name"],
                    index_id=links["entities"][int(entry["id"])]["id"],
                )
                for entry in context_data[key]
            ]
        if key == "relationships":
            updated_entry = [
                dict(
                    {k: entry[k] for k in entry},
                    source=entry["source"].split("-")[0],
                    target=entry["target"].split("-")[0],
                    index_name=links["relationships"][int(entry["id"])]["index_name"],
                    index_id=links["relationships"][int(entry["id"])]["id"],
                )
                for entry in context_data[key]
            ]
        if key == "claims":
            updated_entry = [
                dict(
                    {k: entry[k] for k in entry},
                    entity=entry["entity"].split("-")[0],
                    index_name=links["covariates"][int(entry["id"])]["index_name"],
                    index_id=links["covariates"][int(entry["id"])]["id"],
                )
                for entry in context_data[key]
            ]
        if key == "sources":
            updated_entry = [
                dict(
                    {k: entry[k] for k in entry},
                    index_name=links["text_units"][int(entry["id"])]["index_name"],
                    index_id=links["text_units"][int(entry["id"])]["id"],
                )
                for entry in context_data[key]
            ]
        updated_context_data[key] = updated_entry
    return updated_context_data


def load_search_prompt(root_dir: str, prompt_config: str | None) -> str | None:
    """
    如果配置了搜索提示,从磁盘加载搜索提示.
    
    如果未配置或文件不存在,返回None,搜索函数将加载其默认值.
    
    Args:
        root_dir: 项目根目录
        prompt_config: 提示配置文件路径
        
    Returns:
        str | None: 加载的搜索提示内容,如果未配置则返回None
    """
    if prompt_config:
        prompt_file = Path(root_dir) / prompt_config
        if prompt_file.exists():
            return prompt_file.read_bytes().decode(encoding="utf-8")
    return None


def create_storage_from_config(output: OutputConfig) -> PipelineStorage:
    """
    从配置创建存储对象.
    
    根据输出配置创建相应的存储实例.
    
    Args:
        output: 输出配置对象
        
    Returns:
        PipelineStorage: 创建的存储实例
    """
    storage_config = output.model_dump()
    return StorageFactory().create_storage(
        storage_type=storage_config["type"],
        kwargs=storage_config,
    )


def create_cache_from_config(cache: CacheConfig, root_dir: str) -> PipelineCache:
    """
    从配置创建缓存对象.
    
    根据缓存配置创建相应的缓存实例.
    
    Args:
        cache: 缓存配置对象
        root_dir: 项目根目录
        
    Returns:
        PipelineCache: 创建的缓存实例
    """
    cache_config = cache.model_dump()
    return CacheFactory().create_cache(
        cache_type=cache_config["type"],
        root_dir=root_dir,
        kwargs=cache_config,
    )
