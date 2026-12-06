"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供从数据库读取 API 密钥的独立功能，作为环境变量的回退方案。

作者: yanguangshun
最后修改时间: 2025-12-19
"""

import logging
import os
import sqlite3
from pathlib import Path
from typing import Dict, Optional

# 初始化此模块的日志记录器
logger = logging.getLogger(__name__)


def find_project_database(project_root: str) -> Optional[Path]:
    """
    在项目层次结构中查找数据库文件.
    
    搜索顺序:
    1. 项目根目录下的 web/backend/data/project.db
    2. 上级目录的 web/backend/data/project.db (向上搜索3级)
    3. 备用搜索: web/backend/app.db (兼容性)
    
    Args:
        project_root (str): 项目根目录路径
        
    Returns:
        Optional[Path]: 数据库文件路径，如果未找到则返回None
    """
    root_path = Path(project_root).resolve()
    
    # 在当前项目目录和父级目录中搜索数据库
    search_paths = [root_path]
    
    # 向上搜索3级目录
    current = root_path
    for _ in range(3):
        parent = current.parent
        if parent != current:  # 防止到达根目录
            search_paths.append(parent)
            current = parent
        else:
            break
    
    # 优先搜索的数据库路径
    db_candidates = [
        "web/backend/data/project.db",  # 主要数据库路径
        "web/backend/app.db",           # 备用路径
    ]
    
    for search_path in search_paths:
        for db_candidate in db_candidates:
            db_path = search_path / db_candidate
            if db_path.exists():
                logger.debug(f"找到数据库文件: {db_path}")
                return db_path
    
    searched_paths = []
    for search_path in search_paths:
        for db_candidate in db_candidates:
            searched_paths.append(search_path / db_candidate)
    
    logger.debug(f"未在以下路径找到数据库文件: {searched_paths}")
    return None


def get_api_keys_from_database(project_root: str) -> Dict[str, str]:
    """
    从数据库中读取所有 API 密钥配置.
    
    Args:
        project_root (str): 项目根目录路径
        
    Returns:
        Dict[str, str]: API 密钥字典，键为配置名，值为配置值
        
    Note:
        - 如果数据库不存在或查询失败，返回空字典
        - 只返回有效的密钥（非空且不是占位符）
    """
    db_path = find_project_database(project_root)
    if not db_path:
        logger.debug("未找到数据库文件，无法读取 API 密钥")
        return {}
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 查询所有系统配置
        cursor.execute("""
            SELECT config_key, config_value 
            FROM system_config 
            WHERE config_key LIKE '%api_key%' OR config_key LIKE '%API_KEY%'
        """)
        
        results = cursor.fetchall()
        conn.close()
        
        # 过滤并转换配置
        api_keys = {}
        for config_key, config_value in results:
            if config_value and config_value.strip():
                # 检查是否为有效的 API 密钥（非占位符）
                if not config_value.startswith('your_') and config_value != 'auto':
                    # 转换数据库配置键到环境变量键
                    env_key = convert_db_key_to_env_key(config_key)
                    if env_key:
                        api_keys[env_key] = config_value
                        logger.debug(f"从数据库读取 API 密钥: {env_key}")
        
        logger.info(f"从数据库读取到 {len(api_keys)} 个有效的 API 密钥")
        return api_keys
        
    except Exception as e:
        logger.warning(f"从数据库读取 API 密钥失败: {e}")
        return {}


def convert_db_key_to_env_key(db_key: str) -> Optional[str]:
    """
    将数据库配置键转换为环境变量键.
    
    Args:
        db_key (str): 数据库中的配置键名
        
    Returns:
        Optional[str]: 对应的环境变量键名，如果无法转换则返回None
        
    Example:
        convert_db_key_to_env_key("openai_api_key") -> "OPENAI_API_KEY"
        convert_db_key_to_env_key("tongyi_api_key") -> "TONGYI_API_KEY"
    """
    # 数据库键到环境变量键的映射
    key_mapping = {
        'openai_api_key': 'OPENAI_API_KEY',
        'tongyi_api_key': 'TONGYI_API_KEY', 
        'google_api_key': 'GOOGLE_API_KEY',
        'tuotian_api_key': 'TUOTIAN_API_KEY',
        'embedding_api_key': 'EMBEDDING_API_KEY',
    }
    
    # 标准化数据库键名（转为小写）
    normalized_key = db_key.lower()
    
    # 直接映射
    if normalized_key in key_mapping:
        return key_mapping[normalized_key]
    
    # 尝试通用转换（snake_case to UPPER_CASE）
    if 'api_key' in normalized_key:
        env_key = normalized_key.upper()
        logger.debug(f"使用通用转换: {db_key} -> {env_key}")
        return env_key
    
    logger.debug(f"无法转换数据库键: {db_key}")
    return None


def get_single_api_key_from_database(project_root: str, env_key: str) -> Optional[str]:
    """
    从数据库中读取单个 API 密钥.
    
    Args:
        project_root (str): 项目根目录路径
        env_key (str): 环境变量键名
        
    Returns:
        Optional[str]: API 密钥值，如果未找到则返回None
    """
    api_keys = get_api_keys_from_database(project_root)
    return api_keys.get(env_key)


def set_missing_env_vars_from_database(project_root: str, required_keys: list[str]) -> Dict[str, str]:
    """
    为缺失的环境变量从数据库中设置值.
    
    Args:
        project_root (str): 项目根目录路径
        required_keys (list[str]): 需要检查的环境变量键名列表
        
    Returns:
        Dict[str, str]: 成功设置的环境变量字典
        
    Note:
        - 只为当前进程中不存在的环境变量设置值
        - 直接修改 os.environ
    """
    api_keys = get_api_keys_from_database(project_root)
    set_vars = {}
    
    for key in required_keys:
        if key not in os.environ and key in api_keys:
            os.environ[key] = api_keys[key]
            set_vars[key] = api_keys[key]
            logger.info(f"从数据库设置环境变量: {key}")
    
    if set_vars:
        logger.info(f"总共从数据库设置了 {len(set_vars)} 个环境变量")
    else:
        logger.debug("没有需要从数据库设置的环境变量")
    
    return set_vars
