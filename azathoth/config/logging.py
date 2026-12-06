


"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供统一的日志记录配置工具函数,用于在Azathoth系统中启用和管理日志记录。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from pathlib import Path

from azathoth.config.enums import ReportingType
from azathoth.config.models.graph_rag_config import GraphRagConfig


def enable_logging(log_filepath: str | Path, verbose: bool = False) -> None:
    """
    启用文件日志记录功能.
    
    此函数配置Python的全局日志系统,将日志输出到指定的文件.
    如果目标目录不存在,会自动创建.日志文件以追加模式打开.
    
    Args:
        log_filepath (str | Path): 日志文件的路径,支持字符串或Path对象
        verbose (bool, optional): 是否启用详细日志模式.
                                 True: 记录DEBUG级别及以上的消息
                                 False: 记录INFO级别及以上的消息
                                 默认为False.
    
    Returns :
        None
        
    Note:
        - 使用追加模式('a')写入日志文件,不会覆盖已有内容
        - 日志格式包含时间戳、毫秒、模块名、级别和消息
        - 自动创建日志文件的父目录
        - 如果文件不存在会自动创建.
        
    Example:
        enable_logging("logs/app.log", verbose=True)
        # 启用详细日志,输出到logs/app.log文件
    """
    # 确保路径为Path对象
    log_filepath = Path(log_filepath)
    
    # 创建日志文件的父目录,如果不存在.
    log_filepath.parent.mkdir(parents=True, exist_ok=True)
    
    # 创建日志文件,如果不存在.
    log_filepath.touch(exist_ok=True)

    # 配置全局日志系统
    logging.basicConfig(
        filename=log_filepath,                                                    # 日志文件路径
        filemode="a",                                                            # 追加模式,不覆盖已有内容
        format="%(asctime)s,%(msecs)d %(name)s %(levelname)s %(message)s",      # 日志格式:时间,毫秒 模块名 级别 消息
        datefmt="%Y-%m-%d %H:%M:%S",                                                      # 时间格式:时:分:秒
        level=logging.DEBUG if verbose else logging.INFO,                       # 根据verbose参数设置日志级别
    )


def enable_logging_with_config(
    config: GraphRagConfig, verbose: bool = False, filename: str = "indexing-engine.log"
) -> tuple[bool, str]:
    """
    根据GraphRag配置启用日志记录.
    
    此函数检查配置中的reporting设置,如果配置为文件类型的报告,
    则启用文件日志记录.这是Azathoth系统中启用日志的标准方式.
    
    Args:
        config (GraphRagConfig): GraphRag系统配置对象,包含reporting配置
        verbose (bool, optional): 是否启用详细日志模式.默认为False
        filename (str, optional): 日志文件名.默认为"indexing-engine.log"
        
    Returns :
        tuple[bool, str]: 包含两个元素的元组
            - bool: 是否成功启用日志记录
            - str: 日志文件的完整路径,如果未启用则为空字符串
            
    Note:
        - 只有当config.reporting.type为ReportingType.file时才会启用文件日志
        - 日志文件路径为:config.reporting.base_dir / filename
        - 如果reporting类型不是file,返回(False, "")
        - 成功启用时,返回(True, 日志文件路径)
        
    Example:
        >>> config = load_config("settings.yaml")
        >>> enabled, log_path = enable_logging_with_config(config, verbose=True)
        >>> if enabled:
        ...     print(f"日志已启用,路径: {log_path}")
        ... else:
        ...     print("日志未启用")
    """
    # 检查配置中的报告类型是否为文件类型
    if config.reporting.type == ReportingType.file:
        # 构建日志文件路径 基础目录 / 文件名
        log_path = Path(config.reporting.base_dir) / filename
        
        # 启用文件日志记录
        enable_logging(log_path, verbose)
        
        # 返回成功状态和日志文件路径
        return (True, str(log_path))
    
    # 如果不是文件类型的报告,返回未启用状态
    return (False, "")
