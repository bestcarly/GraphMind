"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于系统配置相关的数据库迁移，包括创建用户表和系统配置表。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
import sqlite3
import json
import hashlib
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

def get_db_path():
    """获取数据库文件路径"""
    base_dir = Path(__file__).parent
    db_path = base_dir / "data" / "project.db"
    return db_path

def create_system_tables():
    """创建用户表和系统配置表"""
    db_path = get_db_path()
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(64) NOT NULL UNIQUE,
                hashed_password VARCHAR(128) NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                created_at VARCHAR(32) NOT NULL,
                updated_at VARCHAR(32) NOT NULL
            )
        """)
        logger.info("用户表创建成功")
        
        # 创建系统配置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_key VARCHAR(64) NOT NULL UNIQUE,
                config_value TEXT,
                config_description VARCHAR(256),
                created_at VARCHAR(32) NOT NULL,
                updated_at VARCHAR(32) NOT NULL
            )
        """)
        logger.info("系统配置表创建成功")
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        logger.exception("创建系统表失败: %s", str(e))
        raise

def migrate_user_config():
    """迁移用户配置从JSON文件到数据库"""
    db_path = get_db_path()
    config_file = Path(__file__).parent / "user_config.json"
    
    if not config_file.exists():
        logger.warning("用户配置文件不存在，跳过迁移")
        return
    
    try:
        # 读取现有配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查是否已经存在用户
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        if user_count == 0:
            # 迁移用户数据
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute("""
                INSERT INTO users (username, hashed_password, is_active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                config_data.get('username', 'admin'),
                config_data.get('hashed_password', ''),
                True,
                current_time,
                current_time
            ))
            logger.info("用户数据迁移成功")
        else:
            logger.info("用户数据已存在，跳过迁移")
        
        conn.commit()
        conn.close()
        
    except Exception as e:
        logger.exception("迁移用户配置失败: %s", str(e))
        raise

def init_default_system_config():
    """初始化默认系统配置"""
    db_path = get_db_path()
    
    default_configs = [
        {
            'key': 'openai_api_key',
            'value': '',
            'description': 'OpenAI API密钥'
        },
        {
            'key': 'tongyi_api_key', 
            'value': '',
            'description': '通义千问API密钥'
        },
        {
            'key': 'google_api_key',
            'value': '',
            'description': 'Google API密钥'
        },
        {
            'key': 'system_name',
            'value': 'TRS Graph分析系统',
            'description': '系统名称'
        },
        {
            'key': 'system_version',
            'value': '1.0.0',
            'description': '系统版本'
        }
    ]
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        for config in default_configs:
            # 检查配置是否已存在
            cursor.execute("SELECT COUNT(*) FROM system_config WHERE config_key = ?", (config['key'],))
            exists = cursor.fetchone()[0] > 0
            
            if not exists:
                cursor.execute("""
                    INSERT INTO system_config (config_key, config_value, config_description, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    config['key'],
                    config['value'],
                    config['description'],
                    current_time,
                    current_time
                ))
                logger.info("初始化系统配置: %s", config['key'])
        
        conn.commit()
        conn.close()
        logger.info("默认系统配置初始化完成")
        
    except Exception as e:
        logger.exception("初始化系统配置失败: %s", str(e))
        raise

def run_migration():
    """执行完整的迁移流程"""
    logger.info("开始系统配置迁移...")
    
    # 1. 创建表
    create_system_tables()
    
    # 2. 迁移用户配置
    migrate_user_config()
    
    # 3. 初始化默认配置
    init_default_system_config()
    
    logger.info("系统配置迁移完成")

if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    run_migration()
