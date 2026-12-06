"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供Azathoth模块的CLI工具函数，包含文件路径验证、配置脱敏等命令行工具功能。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import argparse
import json
from pathlib import Path


def file_exist(path):
    """
    检查文件是否存在.
    
    用于argparse参数验证，确保指定的文件路径存在且为文件.
    
    Args:
        path: 文件路径
        
    Returns :
        str: 验证通过的文件路径
        
    Raises :
        argparse.ArgumentTypeError: 当文件不存在时抛出
    """
    if not Path(path).is_file():
        msg = f"File not found: {path}"
        raise argparse.ArgumentTypeError(msg)
    return path


def dir_exist(path):
    """
    检查目录是否存在.
    
    用于argparse参数验证，确保指定的目录路径存在且为目录.
    
    Args:
        path: 目录路径
        
    Returns :
        str: 验证通过的目录路径
        
    Raises :
        argparse.ArgumentTypeError: 当目录不存在时抛出
    """
    if not Path(path).is_dir():
        msg = f"Directory not found: {path}"
        raise argparse.ArgumentTypeError(msg)
    return path


def redact(config: dict) -> str:
    """
    对配置对象中的敏感信息进行脱敏处理.
    
    递归遍历配置字典，将敏感字段（如API密钥、连接字符串等）替换为脱敏标记，
    确保日志和错误信息中不会泄露敏感数据.
    
    Args:
        config (dict): 需要脱敏的配置字典
        
    Returns :
        str: 脱敏后的JSON字符串，格式化输出
        
    Note:
        敏感字段包括：api_key, connection_string, container_name, 
        organization, default_vector_store
    """
    # 脱敏敏感配置信息
    def redact_dict(config: dict) -> dict:
        if not isinstance(config, dict):
            return config

        result = {}
        for key, value in config.items():
            if key in {
                "api_key",
                "connection_string",
                "container_name",
                "organization",
                "default_vector_store",
            }:
                if value is not None:
                    result[key] = "==== REDACTED ===="
            elif isinstance(value, dict):
                result[key] = redact_dict(value)
            elif isinstance(value, list):
                result[key] = [redact_dict(i) for i in value]
            else:
                result[key] = value
        return result

    redacted_dict = redact_dict(config)
    return json.dumps(redacted_dict, indent=4)
