"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块定义任务调度相关的API接口和数据模型.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

try:
    from background_scheduler import (
        submit_analysis_task,
        get_task_status,
        get_tasks_by_project,
        cancel_task,
        get_scheduler_status,
        get_scheduler
    )
except ImportError:
    from .background_scheduler import (
        submit_analysis_task,
        get_task_status,
        get_tasks_by_project,
        cancel_task,
        get_scheduler_status,
        get_scheduler
    )

# 配置日志记录器
logger = logging.getLogger(__name__)


# Pydantic 模型定义

class TaskSubmissionRequest(BaseModel):
    """任务提交请求模型."""
    
    project_name: str = Field(..., description="项目名称")
    method: str = Field(default="standard", description="分析方法")
    is_update_run: bool = Field(default=False, description="是否为增量更新")
    memory_profile: bool = Field(default=False, description="是否启用内存分析")
    cache: bool = Field(default=True, description="是否使用缓存")
    dry_run: bool = Field(default=False, description="是否为干运行")
    skip_validation: bool = Field(default=False, description="是否跳过验证")
    force_rebuild: bool = Field(default=False, description="是否强制重建")
    priority: int = Field(default=0, description="任务优先级")
    created_by: Optional[str] = Field(default=None, description="创建者")


class TaskResponse(BaseModel):
    """任务响应模型."""
    
    id: str = Field(..., description="任务ID")
    project_name: str = Field(..., description="项目名称")
    task_type: str = Field(..., description="任务类型")
    status: str = Field(..., description="任务状态")
    progress: int = Field(..., description="任务进度(0-100)")
    priority: int = Field(..., description="任务优先级")
    created_at: Optional[str] = Field(default=None, description="创建时间")
    started_at: Optional[str] = Field(default=None, description="开始时间")
    updated_at: Optional[str] = Field(default=None, description="更新时间")
    completed_at: Optional[str] = Field(default=None, description="完成时间")
    parameters: Optional[Dict[str, Any]] = Field(default=None, description="任务参数")
    result: Optional[str] = Field(default=None, description="任务结果")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    created_by: Optional[str] = Field(default=None, description="创建者")
    worker_id: Optional[str] = Field(default=None, description="工作进程ID")
    request_id: Optional[str] = Field(default=None, description="分析业务流程Request-ID")
    estimated_duration: Optional[int] = Field(default=None, description="预估时长(秒)")
    actual_duration: Optional[int] = Field(default=None, description="实际时长(秒)")


class TaskListResponse(BaseModel):
    """任务列表响应模型."""
    
    tasks: List[TaskResponse] = Field(..., description="任务列表")
    total: int = Field(..., description="任务总数")


class SchedulerStatusResponse(BaseModel):
    """调度器状态响应模型."""
    
    is_running: bool = Field(..., description="调度器是否运行中")
    check_interval: int = Field(..., description="检查间隔(秒)")
    max_concurrent_tasks: int = Field(..., description="最大并发任务数")
    current_tasks_count: int = Field(..., description="当前任务数")
    current_task_ids: List[str] = Field(..., description="当前任务ID列表")
    worker_id: str = Field(..., description="工作进程ID")
    worker_stats: Dict[str, Any] = Field(..., description="工作进程统计")


class APIResponse(BaseModel):
    """通用API响应模型."""
    
    success: bool = Field(..., description="操作是否成功")
    message: str = Field(..., description="响应消息")
    data: Optional[Any] = Field(default=None, description="响应数据")
    error: Optional[str] = Field(default=None, description="错误信息")


# API函数定义

def submit_task_api(request: TaskSubmissionRequest) -> APIResponse:
    """提交分析任务API."""
    
    try:
        logger.info("Submitting analysis task for project: %s", request.project_name)
        
        # 准备任务参数
        parameters = {
            "method": request.method,
            "is_update_run": request.is_update_run,
            "memory_profile": request.memory_profile,
            "cache": request.cache,
            "dry_run": request.dry_run,
            "skip_validation": request.skip_validation,
            "force_rebuild": request.force_rebuild,
        }
        
        # 提交任务
        task_id = submit_analysis_task(
            project_name=request.project_name,
            parameters=parameters,
            priority=request.priority,
            created_by=request.created_by
        )
        
        # 获取任务状态
        task_status = get_task_status(task_id)
        
        if not task_status:
            logger.error("Failed to retrieve task status after submission: %s", task_id)
            return APIResponse(
                success=False,
                message="Failed to retrieve task status",
                error="Task status not found after submission"
            )
        
        logger.info("Successfully submitted task %s for project %s", task_id, request.project_name)
        
        return APIResponse(
            success=True,
            message="Task submitted successfully",
            data=TaskResponse(**task_status)
        )
        
    except Exception as e:
        logger.error("Failed to submit task for project %s: %s", request.project_name, str(e))
        return APIResponse(
            success=False,
            message="Failed to submit task",
            error=str(e)
        )


def get_task_status_api(task_id: str) -> APIResponse:
    """获取任务状态API."""
    
    try:
        logger.debug("Getting status for task: %s", task_id)
        
        task_status = get_task_status(task_id)
        
        if not task_status:
            logger.warning("Task not found: %s", task_id)
            return APIResponse(
                success=False,
                message="Task not found",
                error=f"Task with ID {task_id} does not exist"
            )
        
        return APIResponse(
            success=True,
            message="Task status retrieved successfully",
            data=TaskResponse(**task_status)
        )
        
    except Exception as e:
        logger.error("Failed to get task status %s: %s", task_id, str(e))
        return APIResponse(
            success=False,
            message="Failed to get task status",
            error=str(e)
        )


def get_project_tasks_api(project_name: str) -> APIResponse:
    """获取项目任务列表API."""
    
    try:
        logger.debug("Getting tasks for project: %s", project_name)
        
        tasks = get_tasks_by_project(project_name)
        
        task_responses = [TaskResponse(**task) for task in tasks]
        
        result = TaskListResponse(
            tasks=task_responses,
            total=len(task_responses)
        )
        
        logger.debug("Found %d tasks for project %s", len(tasks), project_name)
        
        return APIResponse(
            success=True,
            message=f"Found {len(tasks)} tasks for project {project_name}",
            data=result
        )
        
    except Exception as e:
        logger.error("Failed to get tasks for project %s: %s", project_name, str(e))
        return APIResponse(
            success=False,
            message="Failed to get project tasks",
            error=str(e)
        )


def cancel_task_api(task_id: str) -> APIResponse:
    """取消任务API."""
    
    try:
        logger.info("Cancelling task: %s", task_id)
        
        success = cancel_task(task_id)
        
        if not success:
            logger.warning("Failed to cancel task: %s", task_id)
            return APIResponse(
                success=False,
                message="Failed to cancel task",
                error="Task cancellation failed or task not found"
            )
        
        logger.info("Successfully cancelled task: %s", task_id)
        
        return APIResponse(
            success=True,
            message="Task cancelled successfully"
        )
        
    except Exception as e:
        logger.error("Failed to cancel task %s: %s", task_id, str(e))
        return APIResponse(
            success=False,
            message="Failed to cancel task",
            error=str(e)
        )


def get_scheduler_status_api() -> APIResponse:
    """获取调度器状态API."""
    
    try:
        logger.debug("Getting scheduler status")
        
        status = get_scheduler_status()
        
        return APIResponse(
            success=True,
            message="Scheduler status retrieved successfully",
            data=SchedulerStatusResponse(**status)
        )
        
    except Exception as e:
        logger.error("Failed to get scheduler status: %s", str(e))
        return APIResponse(
            success=False,
            message="Failed to get scheduler status",
            error=str(e)
        )


def get_all_tasks_api(limit: int = 100, offset: int = 0) -> APIResponse:
    """获取所有任务列表API."""
    
    try:
        logger.debug("Getting all tasks: limit=%d, offset=%d", limit, offset)
        
        scheduler = get_scheduler()
        tasks = scheduler.task_scheduler.get_all_tasks(limit=limit, offset=offset)
        
        task_responses = [TaskResponse(**task) for task in tasks]
        
        result = TaskListResponse(
            tasks=task_responses,
            total=len(task_responses)
        )
        
        logger.debug("Found %d tasks", len(tasks))
        
        return APIResponse(
            success=True,
            message=f"Found {len(tasks)} tasks",
            data=result
        )
        
    except Exception as e:
        logger.error("Failed to get all tasks: %s", str(e))
        return APIResponse(
            success=False,
            message="Failed to get all tasks",
            error=str(e)
        )


def cleanup_old_tasks_api(days: int = 30) -> APIResponse:
    """清理旧任务API."""
    
    try:
        logger.info("Cleaning up tasks older than %d days", days)
        
        scheduler = get_scheduler()
        deleted_count = scheduler.task_scheduler.cleanup_old_tasks(days=days)
        
        logger.info("Successfully cleaned up %d old tasks", deleted_count)
        
        return APIResponse(
            success=True,
            message=f"Successfully cleaned up {deleted_count} old tasks"
        )
        
    except Exception as e:
        logger.error("Failed to cleanup old tasks: %s", str(e))
        return APIResponse(
            success=False,
            message="Failed to cleanup old tasks",
            error=str(e)
        )
