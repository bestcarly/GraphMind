
"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于JSON格式数据文件的加载和预处理, 提供异步JSON文件读取、数据列处理和元数据增强功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging

import pandas as pd

from azathoth.config.models.input_config import InputConfig
from azathoth.index.input.util import load_files, process_data_columns
from azathoth.logger.base import ProgressLogger
from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息


async def load_json(
    config: InputConfig,
    progress: ProgressLogger | None,
    storage: PipelineStorage,
) -> pd.DataFrame:
    """
    从指定目录异步加载JSON格式的输入文件.
    
    该函数读取配置指定目录下的所有JSON文件, 对每个文件进行以下处理:
    1. 异步读取JSON文件内容;
    2. 解析JSON数据为Python对象;
    3. 处理单个对象和数组对象两种情况;
    4. 处理分组元数据和附加列;
    5. 应用数据列预处理规则;
    6. 添加文件创建时间元数据.
    
    参数:
        config (InputConfig): 输入配置对象, 包含基础目录、编码等设置.
        progress (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
        storage (PipelineStorage): 流水线存储对象, 用于文件访问和元数据获取.
    
    返回:
        pd.DataFrame: 合并后的DataFrame, 包含所有JSON文件的数据和元数据.
    """
    log.info("从 %s 加载JSON文件", config.base_dir)

    async def load_file(path: str, group: dict | None) -> pd.DataFrame:
        """
        异步加载单个JSON文件的内部函数.
        
        参数:
            path (str): JSON文件的存储路径.
            group (dict | None): 分组元数据字典, 用于添加额外的标识列(可选).
        
        返回:
            pd.DataFrame: 处理后的文件数据, 包含原始数据和增强元数据.
        """
        # 处理分组元数据, 确保group不为None
        if group is None:
            group = {}
        
        # 异步读取JSON文件内容
        text = await storage.get(path, encoding=config.encoding)
        # 解析JSON字符串为Python对象
        as_json = json.loads(text)
        # JSON文件可能是单个对象或对象数组, 统一处理为列表
        rows = as_json if isinstance(as_json, list) else [as_json]
        # 创建DataFrame
        data = pd.DataFrame(rows)

        # 添加分组相关的额外列
        additional_keys = group.keys()
        if len(additional_keys) > 0:
            # 为每行数据添加分组标识列
            data[[*additional_keys]] = data.apply(
                lambda _row: pd.Series([group[key] for key in additional_keys]), axis=1
            )

        # 应用数据列预处理规则
        data = process_data_columns(data, config, path)

        # 获取文件创建时间并添加到每行数据
        creation_date = await storage.get_creation_date(path)
        data["creation_date"] = data.apply(lambda _: creation_date, axis=1)

        return data

    # 调用通用文件加载器, 传入JSON文件加载函数
    return await load_files(load_file, config, storage, progress)
