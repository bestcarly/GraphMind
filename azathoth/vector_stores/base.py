"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了向量存储系统的基础抽象类和数据模型,为所有向量存储实现提供统一的接口规范。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from azathoth.data_model.types import TextEmbedder

DEFAULT_VECTOR_SIZE: int = 1536
"""默认向量维度大小,适用于大多数OpenAI嵌入模型."""


@dataclass
class VectorStoreDocument:
    """
    存储在向量存储中的文档.
    
    表示一个包含文本内容和向量表示的文档,支持额外的元数据属性.
    
    Attributes :
        id: 文档的唯一标识符
        text: 文档的文本内容
        vector: 文档的向量表示
        attributes: 额外的元数据属性,如标题、日期范围等
    """

    id: str | int
    """文档的唯一标识符."""

    text: str | None
    """文档的文本内容."""

    vector: list[float] | None
    """文档的向量表示."""

    attributes: dict[str, Any] = field(default_factory=dict)
    """存储任何额外的元数据,例如标题、日期范围等."""


@dataclass
class VectorStoreSearchResult:
    """
    向量存储搜索结果.
    
    表示向量搜索的结果,包含找到的文档和相似度分数.
    
    Attributes :
        document: 找到的文档
        score: 相似度分数,范围在-1到1之间,越高表示越相似
    """

    document: VectorStoreDocument
    """找到的文档."""

    score: float
    """相似度分数,范围在-1到1之间,越高表示越相似."""


class BaseVectorStore(ABC):
    """
    向量存储数据访问类的基类.
    
    定义了向量存储系统的统一接口,所有具体的向量存储实现都必须继承此类.
    提供了文档加载、向量搜索、文本搜索等核心功能的抽象方法.
    
    Features:
    - 文档加载和管理
    - 向量相似性搜索
    - 文本相似性搜索
    - ID过滤和搜索
    - 连接管理
    """

    def __init__(
        self,
        collection_name: str,
        db_connection: Any | None = None,
        document_collection: Any | None = None,
        query_filter: Any | None = None,
        **kwargs: Any,
    ):
        """
        初始化向量存储基类.
        
        Args:
            collection_name: 集合名称,用于标识向量存储中的文档集合
            db_connection: 数据库连接对象
            document_collection: 文档集合对象
            query_filter: 查询过滤器
            **kwargs: 其他初始化参数
        """
        self.collection_name = collection_name
        self.db_connection = db_connection
        self.document_collection = document_collection
        self.query_filter = query_filter
        self.kwargs = kwargs

    @abstractmethod
    def connect(self, **kwargs: Any) -> None:
        """
        连接到向量存储.
        
        建立与向量数据库的连接,初始化必要的客户端和配置.
        
        Args:
            **kwargs: 连接参数,如URL、API密钥、认证信息等
        """

    @abstractmethod
    def load_documents(
        self, documents: list[VectorStoreDocument], overwrite: bool = True
    ) -> None:
        """
        将文档加载到向量存储中.
        
        将文档列表加载到向量存储中,支持覆盖现有数据.
        
        Args:
            documents: 要加载的文档列表
            overwrite: 是否覆盖现有数据,默认为True
        """

    @abstractmethod
    def similarity_search_by_vector(
        self, query_embedding: list[float], k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        执行基于向量的相似性搜索.
        
        使用向量进行近似最近邻(ANN)搜索,返回最相似的文档.
        
        Args:
            query_embedding: 查询向量
            k: 返回结果数量,默认为10
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 搜索结果列表,按相似度排序
        """

    @abstractmethod
    def similarity_search_by_text(
        self, text: str, text_embedder: TextEmbedder, k: int = 10, **kwargs: Any
    ) -> list[VectorStoreSearchResult]:
        """
        执行基于文本的相似性搜索.
        
        将文本转换为向量后执行相似性搜索.
        
        Args:
            text: 查询文本
            text_embedder: 文本嵌入器,用于将文本转换为向量
            k: 返回结果数量,默认为10
            **kwargs: 其他搜索参数
            
        Returns:
            list[VectorStoreSearchResult]: 搜索结果列表
        """

    @abstractmethod
    def filter_by_id(self, include_ids: list[str] | list[int]) -> Any:
        """
        构建按ID过滤的查询过滤器.
        
        创建一个查询过滤器,用于限制搜索结果只包含指定ID的文档.
        
        Args:
            include_ids: 要包含的ID列表
            
        Returns:
            Any: 查询过滤器对象
        """

    @abstractmethod
    def search_by_id(self, id: str) -> VectorStoreDocument:
        """
        根据ID搜索文档.
        
        通过文档ID直接查找特定的文档.
        
        Args:
            id: 文档ID
            
        Returns:
            VectorStoreDocument: 找到的文档,如果未找到则返回空文档
        """
