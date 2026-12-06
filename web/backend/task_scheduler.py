"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现任务调度管理功能, 包括任务创建、状态管理、队列调度等功能.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

try:
    from models import AnalysisTask, TaskQueue, WorkerStatus
    from database import SessionLocal
except ImportError:
    from .models import AnalysisTask, TaskQueue, WorkerStatus
    from .database import SessionLocal

# 配置日志记录器
logger = logging.getLogger(__name__)


class TaskStatus:
    """任务状态常量."""
    
    PENDING = "pending"
    RUNNING = "running"  
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QueueStatus:
    """队列状态常量."""
    
    WAITING = "waiting"
    PROCESSING = "processing"
    COMPLETED = "completed"


class WorkerStatusType:
    """工作进程状态常量."""
    
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"


class TaskSchedulerError(Exception):
    """任务调度器异常类."""
    pass


class TaskScheduler:
    """任务调度管理器."""
    
    def __init__(self, worker_id: str = None):
        """初始化任务调度器."""
        self.worker_id = worker_id or f"worker_{uuid.uuid4().hex[:8]}"
        self.is_running = False
        self.current_task = None
        
        # 确保工作进程状态记录存在
        self._register_worker()
        
        logger.info("Task scheduler initialized with worker_id: %s", self.worker_id)
    
    def _register_worker(self):
        """注册工作进程状态."""
        try:
            with SessionLocal() as db:
                worker = db.query(WorkerStatus).filter(WorkerStatus.id == self.worker_id).first()
                if not worker:
                    worker = WorkerStatus(
                        id=self.worker_id,
                        status=WorkerStatusType.IDLE,
                        started_at=datetime.utcnow()
                    )
                    db.add(worker)
                else:
                    worker.status = WorkerStatusType.IDLE
                    worker.last_heartbeat = datetime.utcnow()
                
                db.commit()
                logger.debug("Worker %s registered successfully", self.worker_id)
        except Exception as e:
            logger.error("Failed to register worker %s: %s", self.worker_id, str(e))
    
    def create_task(
        self,
        project_name: str,
        task_type: str = "analysis",
        parameters: Dict[str, Any] = None,
        priority: int = 0,
        created_by: str = None,
        estimated_duration: int = None
    ) -> str:
        """创建新的分析任务."""
        
        task_id = f"task_{project_name}_{uuid.uuid4().hex[:8]}"
        
        try:
            with SessionLocal() as db:
                # 检查是否已有相同项目的pending/running任务
                existing_task = db.query(AnalysisTask).filter(
                    and_(
                        AnalysisTask.project_name == project_name,
                        or_(
                            AnalysisTask.status == TaskStatus.PENDING,
                            AnalysisTask.status == TaskStatus.RUNNING
                        )
                    )
                ).first()
                
                if existing_task:
                    logger.warning("Project %s already has a pending/running task: %s", 
                                 project_name, existing_task.id)
                    return existing_task.id
                
                # 创建新任务
                task = AnalysisTask(
                    id=task_id,
                    project_name=project_name,
                    task_type=task_type,
                    status=TaskStatus.PENDING,
                    priority=priority,
                    parameters=parameters or {},
                    created_by=created_by,
                    estimated_duration=estimated_duration
                )
                db.add(task)
                
                # 加入任务队列
                queue_item = TaskQueue(
                    task_id=task_id,
                    priority=priority,
                    status=QueueStatus.WAITING
                )
                db.add(queue_item)
                
                db.commit()
                
                logger.info("Created task %s for project %s", task_id, project_name)
                return task_id
                
        except Exception as e:
            logger.error("Failed to create task for project %s: %s", project_name, str(e))
            raise TaskSchedulerError(f"Failed to create task: {str(e)}")
    
    def update_task_status(
        self,
        task_id: str,
        status: str,
        progress: int = None,
        result: str = None,
        error_message: str = None,
        request_id: str = None
    ) -> bool:
        """更新任务状态."""
        
        try:
            with SessionLocal() as db:
                task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
                if not task:
                    logger.warning("Task %s not found", task_id)
                    return False
                
                old_status = task.status
                task.status = status
                task.updated_at = datetime.utcnow()
                
                if progress is not None:
                    logger.info(f"Task {task_id} progress update: {progress}%")
                    task.progress = progress
                
                if result is not None:
                    task.result = result
                
                if error_message is not None:
                    task.error_message = error_message
                
                if request_id is not None:
                    task.request_id = request_id
                
                # 根据状态设置时间戳
                if status == TaskStatus.RUNNING and old_status == TaskStatus.PENDING:
                    task.started_at = datetime.utcnow()
                    task.worker_id = self.worker_id
                elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    task.completed_at = datetime.utcnow()
                    if task.started_at:
                        duration = (task.completed_at - task.started_at).total_seconds()
                        task.actual_duration = int(duration)
                
                db.commit()
                
                logger.info("Updated task %s status from %s to %s", task_id, old_status, status)
                return True
                
        except Exception as e:
            logger.error("Failed to update task %s: %s", task_id, str(e))
            return False
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态信息."""
        
        try:
            with SessionLocal() as db:
                task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
                if not task:
                    return None
                
                return {
                    "id": task.id,
                    "project_name": task.project_name,
                    "task_type": task.task_type,
                    "status": task.status,
                    "progress": task.progress,
                    "priority": task.priority,
                    "created_at": task.created_at.isoformat() if task.created_at else None,
                    "started_at": task.started_at.isoformat() if task.started_at else None,
                    "updated_at": task.updated_at.isoformat() if task.updated_at else None,
                    "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                    "parameters": task.parameters,
                    "result": task.result,
                    "error_message": task.error_message,
                    "created_by": task.created_by,
                    "worker_id": task.worker_id,
                    "request_id": task.request_id,
                    "estimated_duration": task.estimated_duration,
                    "actual_duration": task.actual_duration
                }
                
        except Exception as e:
            logger.error("Failed to get task status for %s: %s", task_id, str(e))
            return None
    
    def get_tasks_by_project(self, project_name: str) -> List[Dict[str, Any]]:
        """获取指定项目的所有任务."""
        
        try:
            with SessionLocal() as db:
                tasks = db.query(AnalysisTask).filter(
                    AnalysisTask.project_name == project_name
                ).order_by(desc(AnalysisTask.created_at)).all()
                
                return [
                    {
                        "id": task.id,
                        "project_name": task.project_name,
                        "task_type": task.task_type,
                        "status": task.status,
                        "progress": task.progress,
                        "priority": task.priority,
                        "created_at": task.created_at.isoformat() if task.created_at else None,
                        "started_at": task.started_at.isoformat() if task.started_at else None,
                        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
                        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                        "parameters": task.parameters,
                        "result": task.result,
                        "error_message": task.error_message,
                        "created_by": task.created_by,
                        "worker_id": task.worker_id,
                        "request_id": task.request_id,
                        "estimated_duration": task.estimated_duration,
                        "actual_duration": task.actual_duration
                    }
                    for task in tasks
                ]
                
        except Exception as e:
            logger.error("Failed to get tasks for project %s: %s", project_name, str(e))
            return []
    
    def get_next_task(self) -> Optional[str]:
        """获取下一个待执行的任务."""
        
        try:
            with SessionLocal() as db:
                # 从队列中获取优先级最高的等待任务
                queue_item = db.query(TaskQueue).filter(
                    TaskQueue.status == QueueStatus.WAITING
                ).order_by(desc(TaskQueue.priority), TaskQueue.enqueued_at).first()
                
                if not queue_item:
                    return None
                
                # 检查对应的任务是否仍然为pending状态
                task = db.query(AnalysisTask).filter(
                    and_(
                        AnalysisTask.id == queue_item.task_id,
                        AnalysisTask.status == TaskStatus.PENDING
                    )
                ).first()
                
                if not task:
                    # 清理无效的队列项
                    queue_item.status = QueueStatus.COMPLETED
                    db.commit()
                    return None
                
                # 标记队列项为处理中
                queue_item.status = QueueStatus.PROCESSING
                queue_item.dequeued_at = datetime.utcnow()
                db.commit()
                
                logger.info("Retrieved next task from queue: %s", task.id)
                return task.id
                
        except Exception as e:
            logger.error("Failed to get next task: %s", str(e))
            return None
    
    def cancel_task(self, task_id: str) -> bool:
        """取消任务."""
        
        try:
            with SessionLocal() as db:
                task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
                if not task:
                    logger.warning("Task %s not found for cancellation", task_id)
                    return False
                
                if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    logger.warning("Cannot cancel task %s with status %s", task_id, task.status)
                    return False
                
                # 更新任务状态
                task.status = TaskStatus.CANCELLED
                task.completed_at = datetime.utcnow()
                task.updated_at = datetime.utcnow()
                
                # 清理队列项
                queue_item = db.query(TaskQueue).filter(TaskQueue.task_id == task_id).first()
                if queue_item:
                    queue_item.status = QueueStatus.COMPLETED
                
                db.commit()
                
                logger.info("Cancelled task %s", task_id)
                return True
                
        except Exception as e:
            logger.error("Failed to cancel task %s: %s", task_id, str(e))
            return False
    
    def get_worker_stats(self) -> Dict[str, Any]:
        """获取工作进程统计信息."""
        
        try:
            with SessionLocal() as db:
                worker = db.query(WorkerStatus).filter(WorkerStatus.id == self.worker_id).first()
                if not worker:
                    return {}
                
                # 更新心跳
                worker.last_heartbeat = datetime.utcnow()
                db.commit()
                
                return {
                    "worker_id": worker.id,
                    "status": worker.status,
                    "current_task_id": worker.current_task_id,
                    "last_heartbeat": worker.last_heartbeat.isoformat() if worker.last_heartbeat else None,
                    "started_at": worker.started_at.isoformat() if worker.started_at else None,
                    "total_tasks_completed": worker.total_tasks_completed,
                    "cpu_usage": worker.cpu_usage,
                    "memory_usage": worker.memory_usage
                }
                
        except Exception as e:
            logger.error("Failed to get worker stats: %s", str(e))
            return {}
    
    def cleanup_old_tasks(self, days: int = 30) -> int:
        """清理旧任务记录."""
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            with SessionLocal() as db:
                # 删除旧的已完成任务
                deleted_tasks = db.query(AnalysisTask).filter(
                    and_(
                        AnalysisTask.completed_at < cutoff_date,
                        or_(
                            AnalysisTask.status == TaskStatus.COMPLETED,
                            AnalysisTask.status == TaskStatus.FAILED,
                            AnalysisTask.status == TaskStatus.CANCELLED
                        )
                    )
                ).delete()
                
                # 删除对应的队列记录
                db.query(TaskQueue).filter(
                    and_(
                        TaskQueue.enqueued_at < cutoff_date,
                        TaskQueue.status == QueueStatus.COMPLETED
                    )
                ).delete()
                
                db.commit()
                
                logger.info("Cleaned up %d old tasks", deleted_tasks)
                return deleted_tasks
                
        except Exception as e:
            logger.error("Failed to cleanup old tasks: %s", str(e))
            return 0

    def get_all_tasks(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """获取所有任务, 支持分页."""
        
        try:
            with SessionLocal() as db:
                tasks = db.query(AnalysisTask).order_by(
                    desc(AnalysisTask.created_at)
                ).offset(offset).limit(limit).all()
                
                return [
                    {
                        "id": task.id,
                        "project_name": task.project_name,
                        "task_type": task.task_type,
                        "status": task.status,
                        "progress": task.progress,
                        "priority": task.priority,
                        "created_at": task.created_at.isoformat() if task.created_at else None,
                        "started_at": task.started_at.isoformat() if task.started_at else None,
                        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
                        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                        "parameters": task.parameters,
                        "result": task.result,
                        "error_message": task.error_message,
                        "created_by": task.created_by,
                        "worker_id": task.worker_id,
                        "request_id": task.request_id,
                        "estimated_duration": task.estimated_duration,
                        "actual_duration": task.actual_duration
                    }
                    for task in tasks
                ]
                
        except Exception as e:
            logger.error("Failed to get all tasks: %s", str(e))
            return []
