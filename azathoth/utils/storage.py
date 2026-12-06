"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供Azathoth运行模块的存储工具函数,支持表格数据的存储、加载、删除和检查操作。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from io import BytesIO

import pandas as pd

from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)


async def load_table_from_storage(name: str, storage: PipelineStorage) -> pd.DataFrame:
    """
    从存储实例中加载parquet格式的表格数据.
    
    从指定的存储后端加载表格数据,支持错误处理和日志记录.
    
    Args:
        name (str): 表格名称,会自动添加.parquet后缀
        storage (PipelineStorage): 存储实例
        
    Returns :
        pd.DataFrame: 加载的表格数据
        
    Raises :
        ValueError: 当指定的表格文件不存在时抛出
        Exception: 当加载过程中发生其他错误时抛出
    """
    filename = f"{name}.parquet"
    if not await storage.has(filename):
        msg = f"Could not find {filename} in storage!"
        raise ValueError(msg)
    try:
        log.info("reading table from storage: %s", filename)
        return pd.read_parquet(BytesIO(await storage.get(filename, as_bytes=True)))
    except Exception:
        log.exception("error loading table from storage: %s", filename)
        raise


async def write_table_to_storage(
    table: pd.DataFrame, name: str, storage: PipelineStorage
) -> None:
    """
    将表格数据写入存储.
    
    将pandas DataFrame转换为parquet格式并存储到指定的存储后端.
    
    Args:
        table (pd.DataFrame): 要存储的表格数据
        name (str): 表格名称,会自动添加.parquet后缀
        storage (PipelineStorage): 存储实例
    """
    await storage.set(f"{name}.parquet", table.to_parquet())


async def delete_table_from_storage(name: str, storage: PipelineStorage) -> None:
    """
    从存储中删除表格数据.
    
    删除指定名称的parquet文件.
    
    Args:
        name (str): 表格名称,会自动添加.parquet后缀
        storage (PipelineStorage): 存储实例
    """
    await storage.delete(f"{name}.parquet")


async def storage_has_table(name: str, storage: PipelineStorage) -> bool:
    """
    检查存储中是否存在指定的表格.
    
    Args:
        name (str): 表格名称,会自动添加.parquet后缀
        storage (PipelineStorage): 存储实例
        
    Returns :
        bool: 如果表格存在返回True,否则返回False
    """
    return await storage.has(f"{name}.parquet")
