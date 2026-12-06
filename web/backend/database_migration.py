"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于数据库结构迁移, 包括analysis_status字段和任务调度相关表.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
import sqlite3
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


def _table_exists(cursor, table_name: str) -> bool:
    """检查表是否存在."""
    cursor.execute("""
        SELECT name FROM sqlite_master 
        WHERE type='table' AND name=?
    """, (table_name,))
    return cursor.fetchone() is not None


def _column_exists(cursor, table_name: str, column_name: str) -> bool:
    """检查列是否存在."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [column[1] for column in cursor.fetchall()]
    return column_name in columns


def migrate_project_table(cursor):
    """迁移Project表, 添加analysis_status字段."""
    if not _column_exists(cursor, "project", "analysis_status"):
        logger.info("添加analysis_status字段到project表")
        cursor.execute("""
            ALTER TABLE project 
            ADD COLUMN analysis_status VARCHAR(64) DEFAULT 'pending'
        """)
        logger.info("analysis_status字段添加成功")
    else:
        logger.info("analysis_status字段已存在, 跳过迁移")


def migrate_analysis_tasks_table(cursor):
    """创建分析任务表."""
    if not _table_exists(cursor, "analysis_tasks"):
        logger.info("创建analysis_tasks表")
        cursor.execute("""
            CREATE TABLE analysis_tasks (
                id VARCHAR(64) PRIMARY KEY,
                project_name VARCHAR(128) NOT NULL,
                task_type VARCHAR(32) NOT NULL DEFAULT 'analysis',
                status VARCHAR(32) NOT NULL DEFAULT 'pending',
                progress INTEGER NOT NULL DEFAULT 0,
                priority INTEGER NOT NULL DEFAULT 0,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                started_at DATETIME,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at DATETIME,
                parameters TEXT,
                result TEXT,
                error_message TEXT,
                log_file VARCHAR(256),
                created_by VARCHAR(64),
                worker_id VARCHAR(64),
                estimated_duration INTEGER,
                actual_duration INTEGER
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX idx_analysis_tasks_project_name ON analysis_tasks(project_name)")
        cursor.execute("CREATE INDEX idx_analysis_tasks_status ON analysis_tasks(status)")
        cursor.execute("CREATE INDEX idx_analysis_tasks_created_at ON analysis_tasks(created_at)")
        
        logger.info("analysis_tasks表创建成功")
    else:
        logger.info("analysis_tasks表已存在, 跳过创建")


def migrate_task_queue_table(cursor):
    """创建任务队列表."""
    if not _table_exists(cursor, "task_queue"):
        logger.info("创建task_queue表")
        cursor.execute("""
            CREATE TABLE task_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id VARCHAR(64) NOT NULL,
                queue_name VARCHAR(64) NOT NULL DEFAULT 'default',
                priority INTEGER NOT NULL DEFAULT 0,
                enqueued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                dequeued_at DATETIME,
                status VARCHAR(32) NOT NULL DEFAULT 'waiting'
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX idx_task_queue_task_id ON task_queue(task_id)")
        cursor.execute("CREATE INDEX idx_task_queue_status ON task_queue(status)")
        cursor.execute("CREATE INDEX idx_task_queue_priority ON task_queue(priority)")
        
        logger.info("task_queue表创建成功")
    else:
        logger.info("task_queue表已存在, 跳过创建")


def migrate_worker_status_table(cursor):
    """创建工作进程状态表."""
    if not _table_exists(cursor, "worker_status"):
        logger.info("创建worker_status表")
        cursor.execute("""
            CREATE TABLE worker_status (
                id VARCHAR(64) PRIMARY KEY,
                status VARCHAR(32) NOT NULL DEFAULT 'idle',
                current_task_id VARCHAR(64),
                last_heartbeat DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                total_tasks_completed INTEGER NOT NULL DEFAULT 0,
                cpu_usage INTEGER,
                memory_usage INTEGER
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX idx_worker_status_status ON worker_status(status)")
        cursor.execute("CREATE INDEX idx_worker_status_heartbeat ON worker_status(last_heartbeat)")
        
        logger.info("worker_status表创建成功")
    else:
        logger.info("worker_status表已存在, 跳过创建")


def migrate_database():
    """执行数据库迁移."""
    # 获取数据库文件路径
    base_dir = Path(__file__).parent
    db_dir = base_dir / "data"
    db_path = db_dir / "project.db"
    
    # 确保数据库目录存在
    db_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        logger.info("开始数据库迁移")
        
        # 执行各个表的迁移
        migrate_project_table(cursor)
        migrate_analysis_tasks_table(cursor)
        migrate_task_queue_table(cursor)
        migrate_worker_status_table(cursor)
        
        # 提交事务
        conn.commit()
        conn.close()
        
        logger.info("数据库迁移完成")
        
    except Exception as e:
        logger.error("数据库迁移失败: %s", str(e))
        raise


def create_tables_from_models():
    """使用SQLAlchemy模型创建表 (推荐方式)."""
    try:
        from database import engine, Base
        from models import AnalysisTask, TaskQueue, WorkerStatus
        
        logger.info("使用SQLAlchemy创建表")
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        logger.info("SQLAlchemy表创建完成")
        
    except Exception as e:
        logger.error("SQLAlchemy表创建失败: %s", str(e))
        # 如果SQLAlchemy方式失败，回退到手动迁移
        logger.info("回退到手动数据库迁移")
        migrate_database()

if __name__ == "__main__":
    migrate_database()