"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供数据安全相关的工具函数，包括敏感信息脱敏、配置安全处理等功能。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import json
import logging
from typing import Any, Dict, List, Union

from azathoth.logger.base import ProgressLogger


def redact(config: dict) -> str:
    """
    对配置对象中的敏感信息进行脱敏处理.
    
    递归遍历配置字典，将敏感字段（如API密钥、连接字符串等）替换为脱敏标记，
    确保日志和错误信息中不会泄露敏感数据.
    
    Args:
        config (dict): 需要脱敏的配置字典
        
    Returns:
        str: 脱敏后的JSON字符串，格式化输出
        
    Note:
        敏感字段包括：api_key, connection_string, container_name, 
        organization, default_vector_store
    """
    # 脱敏敏感配置信息
    def redact_dict(config: Union[Dict, List, Any]) -> Union[Dict, List, Any]:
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
                else:
                    result[key] = value
            elif isinstance(value, dict):
                result[key] = redact_dict(value)
            elif isinstance(value, list):
                result[key] = [redact_dict(i) for i in value]
            else:
                result[key] = value
        return result

    redacted_dict = redact_dict(config)
    return json.dumps(redacted_dict, indent=4)


def redact_sensitive_fields(data: Dict[str, Any], sensitive_fields: List[str] = None) -> Dict[str, Any]:
    """
    对指定字段进行脱敏处理.
    
    允许自定义敏感字段列表，对数据进行更灵活的脱敏处理.
    
    Args:
        data: 需要脱敏的数据字典
        sensitive_fields: 自定义的敏感字段列表，如果为None则使用默认列表
        
    Returns:
        Dict[str, Any]: 脱敏后的数据字典
    """
    if sensitive_fields is None:
        sensitive_fields = [
            "api_key", "password", "token", "secret", "connection_string",
            "container_name", "organization", "default_vector_store"
        ]
    
    def _redact_recursive(obj: Any) -> Any:
        if isinstance(obj, dict):
            result = {}
            for key, value in obj.items():
                if key.lower() in [field.lower() for field in sensitive_fields]:
                    result[key] = "==== REDACTED ====" if value is not None else value
                else:
                    result[key] = _redact_recursive(value)
            return result
        elif isinstance(obj, list):
            return [_redact_recursive(item) for item in obj]
        else:
            return obj
    
    return _redact_recursive(data)


def mask_string(value: str, mask_char: str = "*", visible_chars: int = 4) -> str:
    """
    对字符串进行掩码处理.
    
    保留字符串开头和结尾的指定字符数，中间部分用掩码字符替换.
    
    Args:
        value: 需要掩码的字符串
        mask_char: 掩码字符，默认为"*"
        visible_chars: 可见字符数量，默认为4
        
    Returns:
        str: 掩码后的字符串
        
    Example:
        >>> mask_string("abcdefghijkl", visible_chars=4)
        'abcd****ijkl'
    """
    if len(value) <= visible_chars * 2:
        return mask_char * len(value)
    
    start = value[:visible_chars]
    end = value[-visible_chars:]
    middle_length = len(value) - visible_chars * 2
    middle = mask_char * min(middle_length, 8)  # 限制掩码长度，避免过长
    
    return f"{start}{middle}{end}"


def create_logger_helpers(logger: ProgressLogger):
    """
    创建日志辅助函数，支持双重日志输出.
    
    为命令行工具创建统一的日志输出函数，同时支持标准日志和进度日志器，
    便于在不同模块中复用一致的日志处理逻辑.
    
    Args:
        logger: 进度日志器实例
        
    Returns:
        tuple: 包含info、error、success三个函数的元组
        
    Example:
        >>> from azathoth.logger.print_progress import PrintProgressLogger
        >>> progress_logger = PrintProgressLogger("")
        >>> info, error, success = create_logger_helpers(progress_logger)
        >>> info("处理完成", verbose=True)
    """
    log = logging.getLogger(__name__)
    
    def info(msg: str, verbose: bool = False):
        """记录信息日志."""
        log.info(msg)
        if verbose:
            logger.info(msg)

    def error(msg: str, verbose: bool = False):
        """记录错误日志."""
        log.error(msg)
        if verbose:
            logger.error(msg)

    def success(msg: str, verbose: bool = False):
        """记录成功日志."""
        log.info(msg)
        if verbose:
            logger.success(msg)

    return info, error, success
