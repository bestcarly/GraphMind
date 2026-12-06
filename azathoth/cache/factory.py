"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于缓存工厂的实现,支持多种缓存类型的创建与注册,为索引引擎提供灵活的缓存后端能力.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from azathoth.config.enums import CacheType
from azathoth.storage.file_pipeline_storage import FilePipelineStorage

if TYPE_CHECKING:
    from azathoth.cache.pipeline_cache import PipelineCache

from azathoth.cache.json_pipeline_cache import JsonPipelineCache
from azathoth.cache.memory_pipeline_cache import InMemoryCache
from azathoth.cache.noop_pipeline_cache import NoopPipelineCache


class CacheFactory:
    """
    缓存工厂类,用于创建和注册不同类型的缓存实现.
    
    该类支持:
    1. 注册自定义缓存类型,便于扩展新的缓存实现;
    2. 根据传入的缓存类型、根目录和参数,实例化对应的缓存对象;
    3. 统一管理所有可用缓存类型,为索引引擎提供灵活的缓存后端能力.
    """

    cache_types: ClassVar[dict[str, type]] = {}

    @classmethod
    def register(cls, cache_type: str, cache: type):
        """
        注册自定义缓存实现.
        
        参数:
            cache_type (str): 缓存类型的唯一标识字符串,如"redis"、"custom"等.
            cache (type): 缓存实现类,需实现PipelineCache接口.
        
        返回:
            None
        """
        cls.cache_types[cache_type] = cache

    @classmethod
    def create_cache(
        cls, cache_type: CacheType | str | None, root_dir: str, kwargs: dict
    ) -> 'PipelineCache':
        """
        根据类型创建或获取缓存对象.
        
        参数:
            cache_type (CacheType | str | None): 缓存类型,可为枚举、字符串或None,如CacheType.memory、"file"等.
            root_dir (str): 缓存文件存储的根目录,用于文件型缓存.
            kwargs (dict): 额外的初始化参数,如base_dir等,会传递给具体缓存实现.
        
        返回:
            PipelineCache: 实例化后的缓存对象,用于流水线缓存读写.
        
        异常:
            ValueError: 当传入未知的缓存类型时抛出.
        """
        if not cache_type:
            return NoopPipelineCache()
        match cache_type:
            case CacheType.none:
                return NoopPipelineCache()
            case CacheType.memory:
                return InMemoryCache()
            case CacheType.file:
                return JsonPipelineCache(
                    FilePipelineStorage(root_dir=root_dir).child(kwargs["base_dir"])
                )
            case _:
                if cache_type in cls.cache_types:
                    return cls.cache_types[cache_type](**kwargs)
                msg = f"Unknown cache type: {cache_type}"
                raise ValueError(msg)
