"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供LanceDB向量存储的实现,基于Apache Arrow的高性能向量数据库,支持高效的向量搜索和文档管理。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json  # noqa: I001
from typing import Any

import pyarrow as pa

from azathoth.data_model.types import TextEmbedder

from azathoth.vector_stores.base import (
    BaseVectorStore,
    VectorStoreDocument,
    VectorStoreSearchResult,
)
import lancedb


class LanceDBVectorStore(BaseVectorStore):
    """
    LanceDB向量存储实现.
    
    基于Apache Arrow的LanceDB向量数据库实现，提供高性能的向量搜索和文档管理功能.
    LanceDB是一个专门为向量搜索优化的数据库，支持高效的ANN搜索和实时更新.
    
    Features:
    - 高性能向量搜索
    - 实时文档更新
    - 支持覆盖和追加模式
    - 灵活的查询过滤
    - 基于距离的相似度计算
    """

    def __init__(self, **kwargs: Any) -> None:
        """
        初始化LanceDB向量存储.
        
        Args:
            **kwargs: 初始化参数，包括collection_name等
        """
        super().__init__(**kwargs)

    def connect(self, **kwargs: Any) -> Any:
        """
        连接到LanceDB向量存储.
        
        建立与LanceDB数据库的连接，如果集合已存在则打开现有集合.
        
        Args:
            **kwargs: 连接参数，必须包含db_uri参数
            
        Note:
            需要提供db_uri参数来指定LanceDB数据库的URI
        """
        self.db_connection = lancedb.connect(kwargs["db_uri"])
        if (
            self.collection_name
            and self.collection_name in self.db_connection.table_names()
        ):
            self.document_collection = self.db_connection.open_table(
                self.collection_name
            )

    def load_documents(
        self, documents: list[VectorStoreDocument], overwrite: bool = True
    ) -> None:
        """
        将文档加载到LanceDB向量存储中.
        
        将文档列表加载到LanceDB表中，支持覆盖现有数据和追加模式.
        文档的attributes字段会被序列化为JSON字符串存储.
        
        Args:
            documents: 要加载的文档列表
            overwrite: 是否覆盖现有数据，True表示覆盖，False表示追加
            
        Note:
            如果修改代码，请确保schema保持不变，特别是vector字段的pyarrow格式，
            因为格式变化可能会破坏向量搜索功能.
        """
        data = [
            {
                "id": document.id,
                "text": document.text,
                "vector": document.vector,
                "attributes": json.dumps(document.attributes),
            }
            for document in documents
            if document.vector is not None
        ]

        if len(data) == 0:
            data = None

        schema = pa.schema([
            pa.field("id", pa.string()),
            pa.field("text", pa.string()),
            pa.field("vector", pa.list_(pa.float64())),
            pa.field("attributes", pa.string()),
        ])
        # 注意: 如果修改下一段代码，请确保schema保持不变.
        #       vector字段的pyarrow格式可能会因操作顺序改变而变化，这会破坏向量搜索.
        if overwrite:
            if data:
                self.document_collection = self.db_connection.create_table(
                    self.collection_name, data=data, mode="overwrite"
                )
            else:
                self.document_collection = self.db_connection.create_table(
                    self.collection_name, schema=schema, mode="overwrite"
                )
        else:
            # 向现有表添加数据
            self.document_collection = self.db_connection.open_table(
                self.collection_name
            )
            if data:
                self.document_collection.add(data)

    def filter_by_id(self, include_ids: list[str] | list[int]) -> Any:
        """
        构建按ID过滤的查询过滤器.
        
        创建一个SQL风格的查询过滤器，用于限制搜索结果只包含指定ID的文档.
        
        Args:
            include_ids: 要包含的ID列表
            
        Returns:
            str: SQL查询过滤器字符串，如果ID列表为空则返回None
        """
        if len(include_ids) == 0:
            self.query_filter = None
        else:
            if isinstance(include_ids[0], str):
                id_filter = ", ".join([f"'{id}'" for id in include_ids])
                self.query_filter = f"id in ({id_filter})"
            else:
                self.query_filter = (
                    f"id in ({', '.join([str(id) for id in include_ids])})"
                )
        return self.query_filter

    def similarity_search_by_vector(
        self, query_embedding: list[float], k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        执行基于向量的相似性搜索.
        
        使用LanceDB的向量搜索功能执行近似最近邻搜索，支持查询过滤.
        相似度分数通过距离转换计算得出.
        
        Args:
            query_embedding: 查询向量
            k: 返回结果数量，默认为10
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 搜索结果列表，按相似度排序
        """
        if self.query_filter:
            docs = (
                self.document_collection.search(
                    query=query_embedding, vector_column_name="vector"
                )
                .where(self.query_filter, prefilter=True)
                .limit(k)
                .to_list()
            )
        else:
            docs = (
                self.document_collection.search(
                    query=query_embedding, vector_column_name="vector"
                )
                .limit(k)
                .to_list()
            )
        return [
            VectorStoreSearchResult(
                document=VectorStoreDocument(
                    id=doc["id"],
                    text=doc["text"],
                    vector=doc["vector"],
                    attributes=json.loads(doc["attributes"]),
                ),
                score=1 - abs(float(doc["_distance"])),
            )
            for doc in docs
        ]

    def similarity_search_by_text(
        self, text: str, text_embedder: TextEmbedder, k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        使用给定输入文本执行相似性搜索.
        
        将文本转换为向量后执行向量相似性搜索.
        
        Args:
            text: 查询文本
            text_embedder: 文本嵌入器，用于将文本转换为向量
            k: 返回结果数量，默认为10
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 搜索结果列表
        """
        query_embedding = text_embedder(text)
        if query_embedding:
            return self.similarity_search_by_vector(query_embedding, k)
        return []

    def search_by_id(self, id: str) -> VectorStoreDocument:
        """
        根据ID搜索文档.
        
        通过文档ID直接查找特定的文档，使用精确匹配.
        
        Args:
            id: 文档ID
            
        返回:
            VectorStoreDocument: 找到的文档,如果未找到则返回空文档
        """
        doc = (
            self.document_collection.search()
            .where(f"id == '{id}'", prefilter=True)
            .to_list()
        )
        if doc:
            return VectorStoreDocument(
                id=doc[0]["id"],
                text=doc[0]["text"],
                vector=doc[0]["vector"],
                attributes=json.loads(doc[0]["attributes"]),
            )
        return VectorStoreDocument(id=id, text=None, vector=None)
