


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于纯文本格式数据文件的加载和预处理, 提供异步文本文件读取、数据增强和元数据处理功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from pathlib import Path

import pandas as pd

from azathoth.config.models.input_config import InputConfig
from azathoth.index.input.util import load_files
from azathoth.index.utils.hashing import gen_sha512_hash
from azathoth.logger.base import ProgressLogger
from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息


async def load_text(
    config: InputConfig,
    progress: ProgressLogger | None,
    storage: PipelineStorage,
) -> pd.DataFrame:
    """
    从指定目录异步加载纯文本格式的输入文件.
    
    该函数读取配置指定目录下的所有文本文件, 对每个文件进行以下处理:
    1. 异步读取文本文件内容;
    2. 使用指定编码解析文本;
    3. 处理分组元数据和附加列;
    4. 生成唯一文档ID;
    5. 添加文件标题和创建时间元数据.
    
    参数:
        config (InputConfig): 输入配置对象, 包含基础目录、编码等设置.
        progress (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
        storage (PipelineStorage): 流水线存储对象, 用于文件访问和元数据获取.
    
    返回:
        pd.DataFrame: 合并后的DataFrame, 包含所有文本文件的内容和元数据.
    """

    async def load_file(path: str, group: dict | None = None) -> pd.DataFrame:
        """
        异步加载单个文本文件的内部函数.
        
        参数:
            path (str): 文本文件的存储路径.
            group (dict | None): 分组元数据字典, 用于添加额外的标识列(可选).
        
        返回:
            pd.DataFrame: 处理后的文件数据, 包含文本内容和元数据信息.
        """
        # 处理分组元数据, 确保group不为None
        if group is None:
            group = {}
        
        # 异步读取文本文件内容, 使用配置的编码
        text = await storage.get(path, encoding=config.encoding)
        
        # 构建数据项, 合并分组信息和文本内容
        new_item = {**group, "text": text}
        
        # 基于所有字段生成唯一文档ID
        new_item["id"] = gen_sha512_hash(new_item, new_item.keys())
        
        # 设置文件标题为文件名
        new_item["title"] = str(Path(path).name)
        
        # 获取并添加文件创建时间
        new_item["creation_date"] = await storage.get_creation_date(path)
        
        return pd.DataFrame([new_item])

    # 调用通用文件加载器, 传入文本文件加载函数
    return await load_files(load_file, config, storage, progress)
