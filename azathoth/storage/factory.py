"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供存储工厂类,实现统一的存储后端创建接口和扩展机制。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from azathoth.config.enums import OutputType
from azathoth.storage.file_pipeline_storage import create_file_storage
from azathoth.storage.memory_pipeline_storage import MemoryPipelineStorage

if TYPE_CHECKING:
    from azathoth.storage.pipeline_storage import PipelineStorage


class StorageFactory:
    """
    存储工厂类.
    
    提供统一的存储后端创建接口,支持内置类型和自定义存储实现.
    实现了工厂模式,可以根据配置或需求动态创建不同类型的存储实例.
    
    Features:
    - 内置存储类型支持
    - 自定义存储注册
    - 统一创建接口
    - 类型安全验证
    """

    storage_types: ClassVar[dict[str, type]] = {}
    """自定义存储类型的注册表,用于扩展新的存储实现."""

    @classmethod
    def register(cls, storage_type: str, storage: type):
        """
        注册自定义存储实现.
        
        允许用户注册自定义的存储类型,实现系统的可扩展性.
        
        Args:
            storage_type: 自定义存储类型的标识符
            storage: 存储类,必须继承自PipelineStorage
        """
        cls.storage_types[storage_type] = storage

    @classmethod
    def create_storage(
        cls, storage_type: OutputType | str, kwargs: dict
    ) -> PipelineStorage:
        """
        根据指定类型创建存储实例.
        
        根据提供的存储类型和参数创建相应的存储实例.
        支持内置类型和自定义类型的创建.
        
        Args:
            storage_type: 存储类型,可以是OutputType枚举或字符串
            kwargs: 创建存储时传递的参数
            
        Returns :
            PipelineStorage: 创建的存储实例
            
        Raises :
            ValueError: 当指定的存储类型不存在时抛出
        """
        match storage_type:
            case OutputType.file:
                return create_file_storage(**kwargs)
            case OutputType.memory:
                return MemoryPipelineStorage()
            case _:
                if storage_type in cls.storage_types:
                    return cls.storage_types[storage_type](**kwargs)
                msg = f"Unknown storage type: {storage_type}"
                raise ValueError(msg)
