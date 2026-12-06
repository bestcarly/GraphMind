


"""
Copyright (c) 2025 yanguangshun AI助手:柳诗言. All rights reserved.

本模块提供读取和加载.env环境配置文件的工具函数。

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
import os
from pathlib import Path

from dotenv import dotenv_values

# 初始化此模块的日志记录器
log = logging.getLogger(__name__)


def read_dotenv(root: str) -> None:
    """
    读取并加载指定根路径下 .env 文件中的环境变量.

    此函数会在给定的根目录中查找 .env 文件,并将其所有键值对加载到当前环境中。已设置的环境变量不会被覆盖。

    参数:
        root (str): 查找 .env 文件的根目录路径

    返回:
        None

    注意:
    - 仅加载 os.environ 中尚不存在的变量
    - 针对成功和失败的情况记录适当的日志信息
    - 使用 dotenv_values 安全地解析 .env 文件
    """
    # 构造 .env 文件的路径
    env_path = Path(root) / ".env"
    
    if env_path.exists():
        log.info("正在从以下位置加载管道 .env 文件: %s", env_path)
        
        # 从 .env 文件中加载键值对
        env_config = dotenv_values(f"{env_path}")
        
        # 设置环境变量,如果值为 None 则使用空字符串
        for key, value in env_config.items():
            if key not in os.environ:
                # 设置环境变量,如果值为 None 则使用空字符串
                os.environ[key] = value or ""
                log.debug("设置环境变量: %s", key)
        
        log.info("成功加载 %d 个环境变量", len(env_config))
    else:
        log.info("未找到 .env 文件,路径: %s", root)
