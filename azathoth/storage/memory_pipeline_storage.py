"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供内存存储的实现,基于字典的快速内存存储,适用于临时数据存储和测试场景。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

from typing import TYPE_CHECKING, Any

from azathoth.storage.file_pipeline_storage import FilePipelineStorage

if TYPE_CHECKING:
    from azathoth.storage.pipeline_storage import PipelineStorage


class MemoryPipelineStorage(FilePipelineStorage):
    """
    内存存储类定义.
    
    基于字典的内存存储实现,继承自FilePipelineStorage以保持接口一致性.
    提供快速的内存数据存储,适用于临时数据、缓存和测试场景.
    
    Features:
    - 快速内存访问
    - 零磁盘I/O开销
    - 临时数据存储
    - 测试环境友好
    """

    _storage: dict[str, Any]
    """内部存储字典,用于存储键值对数据."""

    def __init__(self):
        """
        初始化内存存储.
        
        创建内部存储字典,继承父类初始化.
        """
        super().__init__()
        self._storage = {}

    async def get(
        self, key: str, as_bytes: bool | None = None, encoding: str | None = None
    ) -> Any:
        """
        获取指定键的值.
        
        Args:
            key: 要获取值的键
            as_bytes: 是否以字节格式返回(在内存存储中忽略)
            encoding: 字符串编码格式(在内存存储中忽略)
            
        Returns :
            Any: 键对应的值,如果键不存在则返回None
        """
        return self._storage.get(key)

    async def set(self, key: str, value: Any, encoding: str | None = None) -> None:
        """
        设置指定键的值.
        
        Args:
            key: 要设置值的键
            value: 要存储的值
            encoding: 字符串编码格式(在内存存储中忽略)
        """
        self._storage[key] = value

    async def has(self, key: str) -> bool:
        """
        检查指定键是否存在.
        
        Args:
            key: 要检查的键
            
        Returns :
            bool: 如果键存在返回True,否则返回False
        """
        return key in self._storage

    async def delete(self, key: str) -> None:
        """
        删除指定键.
        
        Args:
            key: 要删除的键
        """
        del self._storage[key]

    async def clear(self) -> None:
        """
        清空存储.
        
        删除所有存储的键值对,释放内存资源.
        """
        self._storage.clear()

    def child(self, name: str | None) -> "PipelineStorage":
        """
        创建子存储实例.
        
        Args:
            name: 子存储名称(在内存存储中忽略)
            
        Returns :
            PipelineStorage: 新的内存存储实例
        """
        return MemoryPipelineStorage()

    def keys(self) -> list[str]:
        """
        返回存储中的键列表.
        
        Returns :
            list[str]: 所有键的列表
        """
        return list(self._storage.keys())
