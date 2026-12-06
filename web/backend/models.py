"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义数据库模型类, 包括项目、用户、系统配置和任务调度模型.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

from sqlalchemy import Boolean, Column, Integer, String, Text, DateTime, JSON
from datetime import datetime

try:
    from database import Base
except ImportError:
    from .database import Base


class Project(Base):
    """项目模型类."""

    __tablename__ = "project"
    
    id = Column(String(64), primary_key=True, index=True, comment="项目存储名称哈希")
    name = Column(String(128), nullable=False, comment="项目名称")
    storage_name = Column(String(64), nullable=False, unique=True, comment="项目存储名称")
    create_time = Column(String(32), nullable=False, comment="项目创建时间")
    subject = Column(String(128), nullable=False, comment="项目所属学科")
    remark = Column(Text, nullable=False, comment="项目备注")
    target = Column(Text, nullable=False, comment="项目分析目标")
    purpose = Column(Text, nullable=False, comment="项目分析用途")
    analysis_status = Column(String(64), nullable=True, default="pending", comment="项目分析状态")


class User(Base):
    """用户模型类."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True, comment="用户ID")
    username = Column(String(64), nullable=False, unique=True, comment="用户名")
    hashed_password = Column(String(128), nullable=False, comment="加密密码")
    is_active = Column(Boolean, default=True, comment="是否激活")
    created_at = Column(String(32), nullable=False, comment="创建时间")
    updated_at = Column(String(32), nullable=False, comment="更新时间")


class SystemConfig(Base):
    """系统配置模型类."""

    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True, comment="配置ID")
    config_key = Column(String(64), nullable=False, unique=True, comment="配置键")
    config_value = Column(Text, comment="配置值")
    config_description = Column(String(256), comment="配置描述")
    created_at = Column(String(32), nullable=False, comment="创建时间")
    updated_at = Column(String(32), nullable=False, comment="更新时间")


class AnalysisTask(Base):
    """分析任务模型类."""

    __tablename__ = "analysis_tasks"

    id = Column(String(64), primary_key=True, index=True, comment="任务ID")
    project_name = Column(String(128), nullable=False, index=True, comment="项目名称")
    task_type = Column(String(32), nullable=False, default="analysis", comment="任务类型")
    status = Column(String(32), nullable=False, default="pending", comment="任务状态: pending/running/completed/failed/cancelled")
    progress = Column(Integer, nullable=False, default=0, comment="任务进度百分比 (0-100)")
    priority = Column(Integer, nullable=False, default=0, comment="任务优先级 (数字越大优先级越高)")
    
    # 时间字段
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, comment="创建时间")
    started_at = Column(DateTime, nullable=True, comment="开始执行时间")
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, comment="最后更新时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")
    
    # 任务详细信息
    parameters = Column(JSON, nullable=True, comment="任务参数 (JSON格式)")
    result = Column(Text, nullable=True, comment="任务结果")
    error_message = Column(Text, nullable=True, comment="错误信息")
    log_file = Column(String(256), nullable=True, comment="日志文件路径")
    
    # 额外信息
    created_by = Column(String(64), nullable=True, comment="创建者")
    worker_id = Column(String(64), nullable=True, comment="执行该任务的工作进程ID")
    request_id = Column(String(16), nullable=True, comment="分析业务流程Request-ID，用于日志过滤")
    estimated_duration = Column(Integer, nullable=True, comment="预估执行时间(秒)")
    actual_duration = Column(Integer, nullable=True, comment="实际执行时间(秒)")


class TaskQueue(Base):
    """任务队列模型类, 用于管理任务调度顺序."""

    __tablename__ = "task_queue"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True, comment="队列ID")
    task_id = Column(String(64), nullable=False, index=True, comment="任务ID")
    queue_name = Column(String(64), nullable=False, default="default", comment="队列名称")
    priority = Column(Integer, nullable=False, default=0, comment="队列中的优先级")
    enqueued_at = Column(DateTime, nullable=False, default=datetime.utcnow, comment="入队时间")
    dequeued_at = Column(DateTime, nullable=True, comment="出队时间")
    status = Column(String(32), nullable=False, default="waiting", comment="队列状态: waiting/processing/completed")


class WorkerStatus(Base):
    """工作进程状态模型类."""

    __tablename__ = "worker_status"

    id = Column(String(64), primary_key=True, comment="工作进程ID")
    status = Column(String(32), nullable=False, default="idle", comment="工作状态: idle/busy/offline")
    current_task_id = Column(String(64), nullable=True, comment="当前执行的任务ID")
    last_heartbeat = Column(DateTime, nullable=False, default=datetime.utcnow, comment="最后心跳时间")
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow, comment="工作进程启动时间")
    total_tasks_completed = Column(Integer, nullable=False, default=0, comment="完成的任务总数")
    cpu_usage = Column(Integer, nullable=True, comment="CPU使用率")
    memory_usage = Column(Integer, nullable=True, comment="内存使用率") 