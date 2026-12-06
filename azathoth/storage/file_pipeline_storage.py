"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供文件存储的实现,基于本地文件系统的存储后端,支持异步文件操作和进度跟踪。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
import os
import re
import shutil
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

import aiofiles
from aiofiles.os import remove
from aiofiles.ospath import exists

from azathoth.logger.base import ProgressLogger
from azathoth.logger.progress import Progress
from azathoth.storage.pipeline_storage import (
    PipelineStorage,
    get_timestamp_formatted_with_local_tz,
)

log = logging.getLogger(__name__)


class FilePipelineStorage(PipelineStorage):
    """
    文件存储类定义.
    
    基于本地文件系统的存储实现,提供异步文件操作和进度跟踪功能.
    支持文件查找、读写、删除等操作,适用于本地数据存储场景.
    
    Features:
    - 异步文件操作
    - 进度跟踪支持
    - 文件模式匹配
    - 子目录管理
    - 创建时间获取
    """

    _root_dir: str
    """根目录路径,所有文件操作都基于此目录."""
    
    _encoding: str
    """默认文件编码格式."""

    def __init__(self, root_dir: str = "", encoding: str = "utf-8"):
        """
        初始化文件存储.
        
        创建根目录并设置默认编码格式.
        
        Args:
            root_dir: 根目录路径,默认为当前目录
            encoding: 默认文件编码格式,默认为utf-8
        """
        self._root_dir = root_dir
        self._encoding = encoding
        Path(self._root_dir).mkdir(parents=True, exist_ok=True)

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
        
        使用文件模式匹配和自定义过滤函数在文件系统中查找文件.
        支持进度跟踪和最大数量限制.
        
        Args:
            file_pattern: 用于匹配文件的正则表达式模式
            base_dir: 基础目录,用于限制搜索范围
            progress: 进度日志记录器,用于报告搜索进度
            file_filter: 自定义过滤条件字典
            max_count: 最大返回文件数量,-1表示返回所有匹配文件
            
        Returns :
            Iterator[tuple[str, dict[str, Any]]]: 文件名和匹配组的迭代器
        """

        def item_filter(item: dict[str, Any]) -> bool:
            """内部过滤函数,用于应用自定义过滤条件."""
            if file_filter is None:
                return True
            return all(
                re.search(value, item[key]) for key, value in file_filter.items()
            )

        search_path = Path(self._root_dir) / (base_dir or "")
        log.info("search %s for files matching %s", search_path, file_pattern.pattern)
        all_files = list(search_path.rglob("**/*"))
        num_loaded = 0
        num_total = len(all_files)
        num_filtered = 0
        for file in all_files:
            match = file_pattern.search(f"{file}")
            if match:
                group = match.groupdict()
                if item_filter(group):
                    filename = f"{file}".replace(self._root_dir, "")
                    if filename.startswith(os.sep):
                        filename = filename[1:]
                    yield (filename, group)
                    num_loaded += 1
                    if max_count > 0 and num_loaded >= max_count:
                        break
                else:
                    num_filtered += 1
            else:
                num_filtered += 1
            if progress is not None:
                progress(_create_progress_status(num_loaded, num_filtered, num_total))

    async def get(
        self, key: str, as_bytes: bool | None = False, encoding: str | None = None
    ) -> Any:
        """
        获取指定键的值.
        
        从文件系统中异步读取指定键对应的文件内容.
        
        Args:
            key: 要获取值的键(文件路径)
            as_bytes: 是否以字节格式返回,默认为False
            encoding: 字符串编码格式,仅在as_bytes=False时有效
            
        Returns :
            Any: 文件内容,如果文件不存在则返回None
        """
        file_path = join_path(self._root_dir, key)

        if await self.has(key):
            return await self._read_file(file_path, as_bytes, encoding)
        if await exists(key):
            # 查找键,因为它可能是从输入加载的新文件,尚未写入存储
            return await self._read_file(key, as_bytes, encoding)

        return None

    async def _read_file(
        self,
        path: str | Path,
        as_bytes: bool | None = False,
        encoding: str | None = None,
    ) -> Any:
        """
        读取文件内容.
        
        异步读取指定路径的文件内容,支持字节和字符串格式.
        
        Args:
            path: 文件路径
            as_bytes: 是否以字节格式读取
            encoding: 字符串编码格式,仅在as_bytes=False时有效
            
        Returns :
            Any: 文件内容
        """
        read_type = "rb" if as_bytes else "r"
        encoding = None if as_bytes else (encoding or self._encoding)

        async with aiofiles.open(
            path,
            cast("Any", read_type),
            encoding=encoding,
        ) as f:
            return await f.read()

    async def set(self, key: str, value: Any, encoding: str | None = None) -> None:
        """
        设置指定键的值.
        
        将值异步写入到指定键对应的文件中.
        
        Args:
            key: 要设置值的键(文件路径)
            value: 要存储的值
            encoding: 字符串编码格式,仅在value为字符串时有效
        """
        is_bytes = isinstance(value, bytes)
        write_type = "wb" if is_bytes else "w"
        encoding = None if is_bytes else encoding or self._encoding
        async with aiofiles.open(
            join_path(self._root_dir, key),
            cast("Any", write_type),
            encoding=encoding,
        ) as f:
            await f.write(value)

    async def has(self, key: str) -> bool:
        """
        检查指定键是否存在.
        
        异步检查文件系统中是否存在指定的文件.
        
        Args:
            key: 要检查的键(文件路径)
            
        Returns :
            bool: 如果文件存在返回True,否则返回False
        """
        return await exists(join_path(self._root_dir, key))

    async def delete(self, key: str) -> None:
        """
        删除指定键.
        
        从文件系统中异步删除指定的文件.
        
        Args:
            key: 要删除的键(文件路径)
        """
        if await self.has(key):
            await remove(join_path(self._root_dir, key))

    async def clear(self) -> None:
        """
        清空存储.
        
        删除根目录下的所有文件和子目录.
        """
        for file in Path(self._root_dir).glob("*"):
            if file.is_dir():
                shutil.rmtree(file)
            else:
                file.unlink()

    def child(self, name: str | None) -> "PipelineStorage":
        """
        创建子存储实例.
        
        创建一个新的文件存储实例,用于子目录管理.
        
        Args:
            name: 子存储名称,None表示返回当前存储实例
            
        Returns :
            PipelineStorage: 子存储实例
        """
        if name is None:
            return self
        return FilePipelineStorage(str(Path(self._root_dir) / Path(name)))

    def keys(self) -> list[str]:
        """
        返回存储中的键列表.
        
        获取根目录下所有文件的名称列表.
        
        Returns :
            list[str]: 所有文件名的列表
        """
        return [item.name for item in Path(self._root_dir).iterdir() if item.is_file()]

    async def get_creation_date(self, key: str) -> str:
        """
        获取文件的创建时间.
        
        异步获取指定文件路径的创建时间.
        
        Args:
            key: 要获取创建时间的键(文件路径)
            
        Returns :
            str: 格式化的创建时间字符串,包含本地时区信息
        """
        file_path = Path(join_path(self._root_dir, key))

        creation_timestamp = file_path.stat().st_ctime
        creation_time_utc = datetime.fromtimestamp(creation_timestamp, tz=timezone.utc)

        return get_timestamp_formatted_with_local_tz(creation_time_utc)


def join_path(file_path: str, file_name: str) -> Path:
    """
    连接路径和文件名.
    
    将路径和文件名连接成完整的文件路径,独立于操作系统.
    
    Args:
        file_path: 基础路径
        file_name: 文件名
        
    Returns :
        Path: 完整的文件路径
    """
    return Path(file_path) / Path(file_name).parent / Path(file_name).name


def create_file_storage(**kwargs: Any) -> PipelineStorage:
    """
    创建基于文件的存储.
    
    根据提供的参数创建文件存储实例.
    
    Args:
        **kwargs: 创建参数,必须包含base_dir
        
    Returns :
        PipelineStorage: 文件存储实例
    """
    base_dir = kwargs["base_dir"]
    log.info("Creating file storage at %s", base_dir)
    return FilePipelineStorage(root_dir=base_dir)


def _create_progress_status(
    num_loaded: int, num_filtered: int, num_total: int
) -> Progress:
    """
    创建进度状态对象.
    
    根据加载、过滤和总数创建进度状态对象.
    
    Args:
        num_loaded: 已加载的文件数量
        num_filtered: 已过滤的文件数量
        num_total: 总文件数量
        
    Returns :
        Progress: 进度状态对象
    """
    return Progress(
        total_items=num_total,
        completed_items=num_loaded + num_filtered,
        description=f"{num_loaded} files loaded ({num_filtered} filtered)",
    )
