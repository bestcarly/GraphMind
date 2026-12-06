"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了流水线缓存接口,为索引引擎提供统一的缓存操作规范,支持异步读写、键值管理、子缓存创建等核心功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from typing import Any


class PipelineCache(metaclass=ABCMeta):
    """
    流水线缓存接口,为索引引擎提供统一的缓存操作规范.
    
    该接口定义了缓存的核心操作:
    1. 异步读写操作 (get/set);
    2. 键值存在性检查 (has);
    3. 键值删除操作 (delete);
    4. 缓存清空操作 (clear);
    5. 子缓存创建 (child).
    
    所有实现类必须提供这些方法的异步实现.
    """

    @abstractmethod
    async def get(self, key: str) -> Any:
        """
        根据键获取缓存值.

        参数:
            key (str): 要获取值的键名.

        返回:
            Any: 对应键的缓存值,如果键不存在则返回None.
        """

    @abstractmethod
    async def set(self, key: str, value: Any, debug_data: dict | None = None) -> None:
        """
        设置键值对到缓存中.
        
        参数:
            key (str): 要设置的键名.
            value (Any): 要缓存的值.
            debug_data (dict | None): 调试信息字典,可选参数.
        
        返回:
            None
        """

    @abstractmethod
    async def has(self, key: str) -> bool:
        """
        检查指定键是否存在于缓存中.

        参数:
            key (str): 要检查的键名.

        返回:
            bool: 如果键存在返回True,否则返回False.
        """

    @abstractmethod
    async def delete(self, key: str) -> None:
        """
        从缓存中删除指定键.
        
        参数:
            key (str): 要删除的键名.

        返回:
            None
        """

    @abstractmethod
    async def clear(self) -> None:
        """
        清空整个缓存.
        
        返回:
            None
        """

    @abstractmethod
    def child(self, name: str) -> 'PipelineCache':
        """
        创建指定名称的子缓存.
        
        参数:
            name (str): 子缓存的名称.
        
        返回:
            PipelineCache: 新创建的子缓存实例.
        """
