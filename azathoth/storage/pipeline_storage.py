"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义了管道存储系统的基础抽象类,为所有存储后端实现提供统一的接口规范。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import re
from abc import ABCMeta, abstractmethod
from collections.abc import Iterator
from datetime import datetime
from typing import Any

from azathoth.logger.base import ProgressLogger


class PipelineStorage(metaclass=ABCMeta):
    """
    管道存储接口抽象类.
    
    为管道系统提供统一的存储接口,定义了管道输出数据的存储规范.
    所有具体的存储实现都必须继承此类并实现所有抽象方法.
    
    Features:
    - 文件查找和过滤
    - 异步数据读写
    - 键值对存储管理
    - 子存储创建
    - 创建时间获取
    """

    @abstractmethod
    def find(
        self,
        file_pattern: re.Pattern[str],
        base_dir: str | None = None,
        progress: ProgressLogger | None = None,
        file_filter: dict[str, Any] | None = None,
        max_count=-1,
    ) -> Iterator[tuple[str, dict[str, Any]]]:
        """
        在存储中查找文件.
        
        使用文件模式匹配和自定义过滤函数在存储中查找文件.
        
        Args:
            file_pattern: 用于匹配文件的正则表达式模式
            base_dir: 基础目录,用于限制搜索范围
            progress: 进度日志记录器,用于报告搜索进度
            file_filter: 自定义过滤条件字典
            max_count: 最大返回文件数量,-1表示返回所有匹配文件
            
        Returns :
            Iterator[tuple[str, dict[str, Any]]]: 文件名和匹配组的迭代器
        """

    @abstractmethod
    async def get(
        self, key: str, as_bytes: bool | None = None, encoding: str | None = None
    ) -> Any:
        """
        获取指定键的值.
        
        从存储中异步获取指定键对应的值,支持字节和字符串格式.
        
        Args:
            key: 要获取值的键
            as_bytes: 是否以字节格式返回,None表示自动判断
            encoding: 字符串编码格式,仅在as_bytes=False时有效
            
        Returns :
            Any: 键对应的值,如果键不存在则返回None
        """

    @abstractmethod
    async def set(self, key: str, value: Any, encoding: str | None = None) -> None:
        """
        设置指定键的值.
        
        将值异步存储到指定键下,支持字节和字符串格式.
        
        Args:
            key: 要设置值的键
            value: 要存储的值
            encoding: 字符串编码格式,仅在value为字符串时有效
        """

    @abstractmethod
    async def has(self, key: str) -> bool:
        """
        检查指定键是否存在.
        
        异步检查存储中是否存在指定的键.
        
        Args:
            key: 要检查的键
            
        Returns :
            bool: 如果键存在返回True,否则返回False
        """

    @abstractmethod
    async def delete(self, key: str) -> None:
        """
        删除指定键.
        
        从存储中异步删除指定的键及其对应的值.
        
        Args:
            key: 要删除的键
        """

    @abstractmethod
    async def clear(self) -> None:
        """
        清空存储.
        
        异步清空整个存储中的所有数据.
        """

    @abstractmethod
    def child(self, name: str | None) -> "PipelineStorage":
        """
        创建子存储实例.
        
        创建一个新的存储实例,通常用于创建命名空间或子目录.
        
        Args:
            name: 子存储名称,None表示返回当前存储实例
            
        Returns :
            PipelineStorage: 子存储实例
        """

    @abstractmethod
    def keys(self) -> list[str]:
        """
        列出所有键.
        
        获取存储中所有键的列表.
        
        Returns :
            list[str]: 所有键的列表
        """

    @abstractmethod
    async def get_creation_date(self, key: str) -> str:
        """
        获取指定键的创建时间.
        
        异步获取指定键对应数据的创建时间.
        
        Args:
            key: 要获取创建时间的键
            
        Returns :
            str: 格式化的创建时间字符串,包含本地时区信息
        """


def get_timestamp_formatted_with_local_tz(timestamp: datetime) -> str:
    """
    获取格式化的本地时区时间戳.
    
    将UTC时间戳转换为本地时区并格式化为字符串.
    
    Args:
        timestamp: UTC时间戳
        
    Returns :
        str: 格式化的本地时区时间字符串,格式为"YYYY-MM-DD HH:MM:SS +ZZZZ"
    """
    creation_time_local = timestamp.astimezone()

    return creation_time_local.strftime("%Y-%m-%d %H:%M:%S %z")
