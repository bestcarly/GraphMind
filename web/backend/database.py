"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于数据库相关操作的实现, 包括连接、模型定义等.

Author: yanguangshun
Last modified: 2025-03-19
"""
# 标准库导入
import logging
from pathlib import Path

# 第三方库导入
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# 配置日志记录器
logger = logging.getLogger(__name__)

# 数据库文件路径
BASE_DIR = Path(__file__).parent.resolve()
DB_DIR = BASE_DIR / "data"
DB_PATH = DB_DIR / "project.db"
logger.debug("数据库路径: %s", DB_PATH)  # 调试日志, 输出数据库实际路径
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()