"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供向量存储工厂类和支持的向量存储类型,实现统一的向量存储创建接口和扩展机制。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from enum import Enum
from typing import ClassVar

from azathoth.vector_stores.base import BaseVectorStore
from azathoth.vector_stores.lancedb import LanceDBVectorStore


class VectorStoreType(str, Enum):
    """
    支持的向量存储类型枚举.
    
    定义了系统中支持的各种向量存储后端类型，每种类型对应不同的向量数据库实现.
    """

    LanceDB = "lancedb"
    """LanceDB向量存储，基于Apache Arrow的高性能向量数据库."""


class VectorStoreFactory:
    """
    向量存储工厂类.
    
    提供统一的向量存储创建接口，支持内置类型和自定义向量存储实现.
    实现了工厂模式，可以根据配置或需求动态创建不同类型的向量存储实例.
    
    Features:
    - 内置向量存储类型支持
    - 自定义向量存储注册
    - 统一创建接口
    - 类型安全验证
    """

    vector_store_types: ClassVar[dict[str, type]] = {}
    """自定义向量存储类型的注册表，用于扩展新的向量存储实现."""

    @classmethod
    def register(cls, vector_store_type: str, vector_store: type):
        """
        注册自定义向量存储实现.
        
        允许用户注册自定义的向量存储类型，实现系统的可扩展性.
        
        Args:
            vector_store_type: 自定义向量存储类型的标识符
            vector_store: 向量存储类，必须继承自BaseVectorStore
        """
        cls.vector_store_types[vector_store_type] = vector_store

    @classmethod
    def create_vector_store(
        cls, vector_store_type: VectorStoreType | str, kwargs: dict
    ) -> BaseVectorStore:
        """
        根据指定类型创建向量存储实例.
        
        根据提供的向量存储类型和参数创建相应的向量存储实例.
        支持内置类型和自定义类型的创建.
        
        Args:
            vector_store_type: 向量存储类型，可以是VectorStoreType枚举或字符串
            kwargs: 创建向量存储时传递的参数
            
        Returns:
            BaseVectorStore: 创建的向量存储实例
            
        Raises:
            ValueError: 当指定的向量存储类型不存在时抛出
        """
        match vector_store_type:
            case VectorStoreType.LanceDB:
                return LanceDBVectorStore(**kwargs)
            case _:
                if vector_store_type in cls.vector_store_types:
                    return cls.vector_store_types[vector_store_type](**kwargs)
                msg = f"Unknown vector store type: {vector_store_type}"
                raise ValueError(msg)
