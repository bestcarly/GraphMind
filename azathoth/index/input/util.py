


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供输入文件处理的通用工具函数, 包括文件加载器和结构化数据列处理功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
import re
from typing import Any

import pandas as pd

from azathoth.config.models.input_config import InputConfig
from azathoth.index.utils.hashing import gen_sha512_hash
from azathoth.logger.base import ProgressLogger
from azathoth.storage.pipeline_storage import PipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息


async def load_files(
    loader: Any,
    config: InputConfig,
    storage: PipelineStorage,
    progress: ProgressLogger | None,
) -> pd.DataFrame:
    """
    通用文件加载器函数, 批量加载文件并应用指定的加载器函数.
    
    该函数是所有文件类型加载器的通用入口, 提供以下功能:
    1. 根据文件模式查找匹配的文件;
    2. 应用文件过滤器筛选文件;
    3. 对每个文件应用指定的加载器函数;
    4. 处理文件加载异常并记录错误;
    5. 合并所有加载的数据并返回结果.
    
    参数:
        loader (Any): 文件加载器函数, 接受(文件路径, 分组信息)参数.
        config (InputConfig): 输入配置对象, 包含文件模式、过滤器等设置.
        storage (PipelineStorage): 流水线存储对象, 用于文件查找和访问.
        progress (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
    
    返回:
        pd.DataFrame: 合并后的DataFrame, 包含所有成功加载的文件数据.
        
    异常:
        ValueError: 当没有找到匹配的文件时抛出.
    """
    # 根据文件模式和过滤器查找匹配的文件
    files = list(
        storage.find(
            re.compile(config.file_pattern),
            progress=progress,
            file_filter=config.file_filter,
        )
    )

    # 检查是否找到了文件
    if len(files) == 0:
        msg = f"No {config.file_type} files found in {config.base_dir}"
        raise ValueError(msg)

    files_loaded = []

    # 逐个处理每个文件
    for file, group in files:
        try:
            # 应用加载器函数处理文件
            files_loaded.append(await loader(file, group))
        except Exception as e:  # noqa: BLE001 (catching Exception is fine here)
            # 记录文件加载失败的警告信息
            log.warning("警告! 加载文件 %s 时出错, 跳过此文件...", file)
            log.warning("错误详情: %s", e)

    # 记录文件处理统计信息
    log.info(
        "找到 %d 个 %s 文件, 成功加载 %d 个", len(files), config.file_type, len(files_loaded)
    )
    
    # 合并所有成功加载的文件数据
    result = pd.concat(files_loaded)
    
    # 记录最终数据统计信息
    total_files_log = (
        f"未过滤的 {config.file_type} 数据总行数: {len(result)}"
    )
    log.info(total_files_log)
    return result


def process_data_columns(
    documents: pd.DataFrame, config: InputConfig, path: str
) -> pd.DataFrame:
    """
    处理DataFrame的配置数据列, 标准化列名和内容.
    
    该函数对结构化数据文件(如CSV、JSON)进行标准化处理:
    1. 生成唯一ID列(如果不存在);
    2. 处理文本列映射和重命名;
    3. 处理标题列映射和重命名;
    4. 确保数据格式符合系统要求.
    
    参数:
        documents (pd.DataFrame): 需要处理的文档数据框.
        config (InputConfig): 输入配置对象, 包含列映射配置.
        path (str): 文件路径, 用于错误日志记录.
    
    返回:
        pd.DataFrame: 处理后的标准化数据框.
    """
    # 如果没有ID列, 生成唯一ID
    if "id" not in documents.columns:
        documents["id"] = documents.apply(
            lambda x: gen_sha512_hash(x, x.keys()), axis=1
        )
    
    # 处理文本列映射
    if config.text_column is not None and "text" not in documents.columns:
        if config.text_column not in documents.columns:
            # 记录文本列未找到的警告
            log.warning(
                "文本列 %s 在文件 %s 中未找到",
                config.text_column,
                path,
            )
        else:
            # 将指定的列映射为标准的text列
            documents["text"] = documents.apply(lambda x: x[config.text_column], axis=1)
    
    # 处理标题列映射
    if config.title_column is not None:
        if config.title_column not in documents.columns:
            # 记录标题列未找到的警告
            log.warning(
                "标题列 %s 在文件 %s 中未找到",
                config.title_column,
                path,
            )
        else:
            # 将指定的列映射为标准的title列
            documents["title"] = documents.apply(
                lambda x: x[config.title_column], axis=1
            )
    else:
        # 如果没有配置标题列, 使用文件路径作为标题
        documents["title"] = documents.apply(lambda _: path, axis=1)
    
    return documents
