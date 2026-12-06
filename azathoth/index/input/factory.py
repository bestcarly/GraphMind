"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于输入数据工厂模式实现, 提供统一的输入数据创建接口, 支持多种文件格式的加载和元数据处理.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import cast

import pandas as pd

from azathoth.config.enums import InputFileType, InputType
from azathoth.config.models.input_config import InputConfig
from azathoth.index.input.csv import load_csv
from azathoth.index.input.docx import load_docx
from azathoth.index.input.json import load_json
from azathoth.index.input.pdf import load_pdf
from azathoth.index.input.text import load_text
from azathoth.logger.base import ProgressLogger
from azathoth.logger.null_progress import NullProgressLogger
from azathoth.storage.file_pipeline_storage import FilePipelineStorage

log = logging.getLogger(__name__)  # 标准Python日志记录器, 用于技术调试信息
# 文件加载器映射表, 将文件类型枚举映射到对应的加载函数
loaders: dict[str, Callable[..., Awaitable[pd.DataFrame]]] = {
    InputFileType.text: load_text,    # 纯文本文件加载器
    InputFileType.csv: load_csv,      # CSV文件加载器
    InputFileType.json: load_json,    # JSON文件加载器
    InputFileType.docx: load_docx,    # Word文档加载器
    InputFileType.pdf: load_pdf,      # PDF文档加载器
}


async def create_input(
    config: InputConfig,
    progress_reporter: ProgressLogger | None = None,
    root_dir: str | None = None,
) -> pd.DataFrame:
    """
    创建流水线输入数据的工厂函数.
    
    该函数根据配置信息创建和加载输入数据, 支持以下功能:
    1. 根据文件类型选择合适的加载器;
    2. 创建适当的存储后端;
    3. 处理元数据列和JSON对象转换;
    4. 提供进度报告和错误处理.
    
    参数:
        config (InputConfig): 输入配置对象, 包含文件类型、基础目录、元数据等设置.
        progress_reporter (ProgressLogger | None): 进度日志记录器, 用于显示加载进度(可选).
        root_dir (str | None): 根目录路径, 与基础目录组合形成完整路径(可选).
        
    返回:
        pd.DataFrame: 加载并处理后的输入数据DataFrame.
        
    异常:
        ValueError: 当文件类型不支持或元数据列不存在时抛出.
    """
    # 设置默认根目录
    root_dir = root_dir or ""
    log.info("从 %s 加载输入数据", config.base_dir)
    # 设置默认进度记录器
    progress_reporter = progress_reporter or NullProgressLogger()

    # 根据输入类型创建存储后端
    match config.type:
        case InputType.file:
            log.info("使用文件存储")
            storage = FilePipelineStorage(
                root_dir=str(Path(root_dir) / (config.base_dir or ""))
            )
        case _:
            # 当前所有输入类型都使用文件存储
            log.info("使用文件存储")
            storage = FilePipelineStorage(
                root_dir=str(Path(root_dir) / (config.base_dir or ""))
            )

    # 检查文件类型是否支持
    if config.file_type in loaders:
        # 创建子进度记录器
        progress = progress_reporter.child(
            f"Loading Input ({config.file_type})", transient=False
        )
        # 获取对应的加载器函数
        loader = loaders[config.file_type]
        # 执行异步加载
        result = await loader(config, progress, storage)
        
        # 将元数据列转换为字符串并将其折叠成一个JSON对象
        if config.metadata:
            if all(col in result.columns for col in config.metadata):
                # 将元数据列合并为一个JSON对象列
                result["metadata"] = result[config.metadata].apply(
                    lambda row: row.to_dict(), axis=1
                )
            else:
                value_error_msg = (
                    "DataFrame中未找到一个或多个元数据列."
                )
                raise ValueError(value_error_msg)

            # 将元数据列转换为字符串类型
            result[config.metadata] = result[config.metadata].astype(str)

        return cast("pd.DataFrame", result)

    # 不支持的文件类型
    msg = f"不支持的文件类型: {config.file_type}"
    raise ValueError(msg)
