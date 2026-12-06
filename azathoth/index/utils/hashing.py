"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供哈希计算工具函数, 包括SHA512哈希生成功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""

from collections.abc import Iterable
from hashlib import sha512
from typing import Any


def gen_sha512_hash(item: dict[str, Any], hashcode: Iterable[str]):
    """
    生成基于字典指定字段的SHA512哈希值.
    
    该函数提供了基于字典字段的哈希计算功能:
    1. 从字典中提取指定字段的值;
    2. 将字段值连接成字符串;
    3. 使用SHA512算法生成哈希值;
    4. 返回十六进制格式的哈希字符串.
    
    参数:
        item (dict[str, Any]): 要计算哈希的字典对象.
        hashcode (Iterable[str]): 用于计算哈希的字段名列表.
            
    返回:
        str: SHA512哈希值的十六进制字符串.
        
    注意事项:
        - 字段值会按顺序连接;
        - 使用UTF-8编码处理字符串;
        - 哈希计算不用于安全目的(usedforsecurity=False);
        - 返回64字符的十六进制哈希值.
    """
    hashed = "".join([str(item[column]) for column in hashcode])
    return f"{sha512(hashed.encode('utf-8'), usedforsecurity=False).hexdigest()}"
