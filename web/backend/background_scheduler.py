"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块实现后台定时任务调度服务, 负责检测和执行分析任务.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import asyncio
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from task_scheduler import TaskScheduler, TaskStatus, WorkerStatusType
    from database import SessionLocal
    from models import WorkerStatus
except ImportError:
    from .task_scheduler import TaskScheduler, TaskStatus, WorkerStatusType
    from .database import SessionLocal
    from .models import WorkerStatus

# 配置日志记录器
logger = logging.getLogger(__name__)


class BackgroundTaskScheduler:
    """后台任务调度服务."""
    
    def __init__(self, check_interval: int = 3, max_concurrent_tasks: int = 1):
        """
        初始化后台任务调度器.
        
        Args:
            check_interval: 检查任务的时间间隔(秒), 默认3秒
            max_concurrent_tasks: 最大并发任务数, 默认1个
        """
        self.check_interval = check_interval
        self.max_concurrent_tasks = max_concurrent_tasks
        self.task_scheduler = TaskScheduler()
        self.is_running = False
        self.current_tasks = {}  # task_id -> asyncio.Task
        self.shutdown_event = threading.Event()
        
        logger.info(
            "Background task scheduler initialized: interval=%ds, max_concurrent=%d",
            check_interval, max_concurrent_tasks
        )
    
    async def start(self):
        """启动后台调度服务."""
        if self.is_running:
            logger.warning("Background scheduler is already running")
            return
        
        self.is_running = True
        logger.info("Starting background task scheduler...")
        
        # 更新工作进程状态为活跃
        await self._update_worker_status(WorkerStatusType.IDLE)
        
        try:
            while self.is_running and not self.shutdown_event.is_set():
                await self._process_pending_tasks()
                await asyncio.sleep(self.check_interval)
        except Exception as e:
            logger.error("Background scheduler encountered error: %s", str(e))
        finally:
            # 等待所有当前任务完成
            await self._wait_for_current_tasks()
            # 更新工作进程状态为离线
            await self._update_worker_status(WorkerStatusType.OFFLINE)
            logger.info("Background task scheduler stopped")
    
    async def stop(self):
        """停止后台调度服务."""
        logger.info("Stopping background task scheduler...")
        self.is_running = False
        self.shutdown_event.set()
        
        # 等待当前任务完成
        await self._wait_for_current_tasks()
    
    async def _process_pending_tasks(self):
        """处理待执行的任务."""
        try:
            # 检查当前并发任务数
            if len(self.current_tasks) >= self.max_concurrent_tasks:
                # 清理已完成的任务
                await self._cleanup_completed_tasks()
                
                # 如果仍然达到最大并发数，跳过本次检查
                if len(self.current_tasks) >= self.max_concurrent_tasks:
                    return
            
            # 获取下一个待执行任务
            task_id = self.task_scheduler.get_next_task()
            if not task_id:
                return
            
            logger.info("Starting execution of task: %s", task_id)
            
            # 创建异步任务执行分析
            analysis_task = asyncio.create_task(self._execute_analysis_task(task_id))
            self.current_tasks[task_id] = analysis_task
            
            # 更新工作进程状态
            await self._update_worker_status(WorkerStatusType.BUSY, task_id)
            
        except Exception as e:
            logger.error("Failed to process pending tasks: %s", str(e))
    
    async def _execute_analysis_task(self, task_id: str):
        """执行分析任务."""
        start_time = time.time()
        current_request_id = None
        
        def read_current_task_logs(request_id=None) -> str:
            """Placeholder function that will be replaced."""
            return ""
        
        try:
            # 获取任务信息
            task_info = self.task_scheduler.get_task_status(task_id)
            if not task_info:
                logger.error("Task %s not found", task_id)
                return
            
            project_name = task_info["project_name"]
            parameters = task_info.get("parameters", {})
            
            logger.info("Executing analysis for project: %s", project_name)
            
            # 获取项目路径
            project_path = self._get_project_path(project_name)
            if not project_path or not Path(project_path).exists():
                error_msg = f"Project path not found: {project_path}"
                logger.error(error_msg)
                self.task_scheduler.update_task_status(
                    task_id, TaskStatus.FAILED, error_message=error_msg
                )
                return
            
            # 更新任务状态为运行中，设置初始日志内容
            task_start_timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            initial_log = f"🚀 分析任务开始执行...\n项目名称: {project_name}\n任务ID: {task_id}\n开始时间: {task_start_timestamp}\n\n正在准备分析环境..."
            self.task_scheduler.update_task_status(task_id, TaskStatus.RUNNING, progress=0, result=initial_log)
            
            # 准备分析参数
            analysis_params = {
                "method": parameters.get("method", "standard"),
                "is_update_run": parameters.get("is_update_run", False),
                "memory_profile": parameters.get("memory_profile", False),
                "cache": parameters.get("cache", True),
                "dry_run": parameters.get("dry_run", False),
                "skip_validation": parameters.get("skip_validation", False),
                "output_dir": parameters.get("output_dir"),
            }
            
            # 定义基于Request-ID的日志过滤函数
            def read_current_task_logs(request_id=None) -> str:
                """根据Request-ID读取当前任务的日志内容，过滤掉历史日志"""
                try:
                    log_path = Path(project_path) / "logs" / "azathoth-index.log"
                    if not log_path.exists():
                        return ""
                    
                    # 读取整个文件
                    with open(log_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    if not request_id:
                        # 如果没有Request-ID，返回最后的部分内容
                        lines = content.split('\n')
                        return '\n'.join(lines[-500:])  # 返回最后500行
                    
                    # 查找Request-ID开始位置
                    request_marker = f"Request-ID: {request_id}"
                    marker_pos = content.find(request_marker)
                    
                    if marker_pos != -1:
                        # 只返回Request-ID之后的内容
                        current_task_content = content[marker_pos:]
                        # 限制内容长度，避免过大
                        lines = current_task_content.split('\n')
                        if len(lines) > 1000:
                            # 保留Request-ID标记行和最后1000行
                            request_marker_lines = []
                            for i, line in enumerate(lines):
                                if request_marker in line:
                                    request_marker_lines = lines[i:i+2]  # 保留标记行和后续1行
                                    break
                            recent_lines = lines[-998:]  # 剩余的998行
                            filtered_lines = request_marker_lines + ["..."] + recent_lines
                            return '\n'.join(filtered_lines)
                        else:
                            return current_task_content
                    else:
                        # 如果没有找到Request-ID，返回等待信息
                        logger.debug("Request-ID %s not found in log file for task %s", request_id, task_id)
                        return f"等待分析开始...\n任务ID: {task_id}\nRequest-ID: {request_id or 'N/A'}"
                        
                except Exception as e:
                    logger.debug("Failed to read current task logs: %s", str(e))
                    return f"日志读取失败: {str(e)}"
            
            
            # 动态导入分析函数
            from azathoth.api.index import build_index_with_core
            
            # 记录当前任务的Request-ID（将在分析开始后从日志中提取）
            current_request_id = None
            
            # 启动定时日志监控任务
            monitor_task = None
            try:
                async def monitor_logs():
                    """定时监控日志并更新任务状态"""
                    nonlocal current_request_id
                    
                    while True:
                        try:
                            # 如果还没有Request-ID，尝试从最新日志中提取
                            if not current_request_id:
                                try:
                                    log_path = Path(project_path) / "logs" / "azathoth-index.log"
                                    if log_path.exists():
                                        with open(log_path, 'r', encoding='utf-8') as f:
                                            # 读取最后50行，查找最新的Request-ID
                                            lines = f.readlines()
                                            recent_lines = lines[-50:] if len(lines) > 50 else lines
                                            
                                            for line in reversed(recent_lines):
                                                if "Request-ID:" in line and "业务模块: index" in line:
                                                    import re
                                                    match = re.search(r'Request-ID:\s*([a-f0-9]{8})', line)
                                                    if match:
                                                        current_request_id = match.group(1)
                                                        logger.info("Found Request-ID for task %s: %s", task_id, current_request_id)
                                                        # 将Request-ID记录到数据库
                                                        self.task_scheduler.update_task_status(
                                                            task_id, TaskStatus.RUNNING, request_id=current_request_id
                                                        )
                                                        break
                                except Exception as e:
                                    logger.debug("Failed to extract Request-ID: %s", str(e))
                            
                            # 读取当前任务的日志（基于Request-ID过滤）
                            log_content = read_current_task_logs(current_request_id)
                            
                            if log_content:
                                # 简单进度计算 - 与顶部进度条逻辑一致
                                task_status = self.task_scheduler.get_task_status(task_id)
                                progress = task_status.get("progress", 0) if task_status else 0  # 任务运行中的基础进度
                                
                                # 从日志内容中尝试提取更准确的进度
                                if "工作流完成" in log_content:
                                    # 计算已完成的工作流数量
                                    import re
                                    workflow_matches = re.findall(r'工作流完成: (\d+)/(\d+)', log_content)
                                    if workflow_matches:
                                        completed, total = map(int, workflow_matches[-1])
                                        progress = min(90, int((completed / total) * 80) + 10)  # 10-90%
                                
                                # 直接更新进度，不做复杂判断
                                self.task_scheduler.update_task_status(
                                    task_id, TaskStatus.RUNNING, progress=progress, result=log_content
                                )
                            
                            await asyncio.sleep(3)  # 每3秒检查一次
                        except Exception as e:
                            logger.debug("Log monitoring error: %s", str(e))
                            await asyncio.sleep(5)  # 出错时等待长一点
                
                # 启动监控任务
                monitor_task = asyncio.create_task(monitor_logs())
                
                # 执行分析
                result = await build_index_with_core(
                    root=project_path,
                    **analysis_params
                )
                
            finally:
                # 停止监控任务
                if monitor_task and not monitor_task.done():
                    monitor_task.cancel()
                    try:
                        await monitor_task
                    except asyncio.CancelledError:
                        pass
            
            # 在分析完成后最后一次读取完整日志
            final_log_content = read_current_task_logs(current_request_id)
            
            execution_time = time.time() - start_time
            
            # 检查结果
            if result.get("success", False):
                logger.info("Analysis completed successfully for project: %s (%.2fs)", 
                           project_name, execution_time)
                
                # 使用过滤后的当前任务日志作为结果
                log_content = final_log_content or f"Analysis completed in {execution_time:.2f} seconds"
                
                self.task_scheduler.update_task_status(
                    task_id, TaskStatus.COMPLETED, progress=100,
                    result=log_content
                )
            else:
                error_msg = result.get("error_message", "Unknown error")
                logger.error("Analysis failed for project %s: %s", project_name, error_msg)
                
                # 使用过滤后的当前任务日志作为错误日志
                error_log = final_log_content or f"Analysis failed: {error_msg}"
                
                self.task_scheduler.update_task_status(
                    task_id, TaskStatus.FAILED, 
                    error_message=error_msg,
                    result=error_log
                )
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = f"Task execution failed: {str(e)}"
            logger.error("Failed to execute analysis task %s: %s", task_id, str(e))
            
            # 尝试读取异常时的当前任务日志
            exception_log = f"Task failed: {error_msg}"
            if read_current_task_logs is not None:
                try:
                    exception_log = read_current_task_logs(current_request_id)
                except Exception as log_error:
                    logger.warning("Failed to read exception log: %s", str(log_error))
            
            self.task_scheduler.update_task_status(
                task_id, TaskStatus.FAILED, 
                error_message=error_msg,
                result=exception_log or f"Task failed: {error_msg}"
            )
        
        finally:
            # 从当前任务列表中移除
            self.current_tasks.pop(task_id, None)
            
            # 如果没有其他任务在运行，更新工作进程状态为空闲
            if not self.current_tasks:
                await self._update_worker_status(WorkerStatusType.IDLE)
    
    def _get_project_path(self, project_name: str) -> Optional[str]:
        """获取项目路径."""
        try:
            # 项目存储在 project 目录下
            base_dir = Path(__file__).parent.parent.parent / "project"
            project_path = base_dir / project_name
            
            if project_path.exists() and project_path.is_dir():
                return str(project_path)
            
            logger.warning("Project directory not found: %s", project_path)
            return None
            
        except Exception as e:
            logger.error("Failed to get project path for %s: %s", project_name, str(e))
            return None
    
    async def _cleanup_completed_tasks(self):
        """清理已完成的任务."""
        completed_tasks = []
        
        for task_id, task in self.current_tasks.items():
            if task.done():
                completed_tasks.append(task_id)
                try:
                    await task  # 确保异常被处理
                except Exception as e:
                    logger.error("Task %s completed with exception: %s", task_id, str(e))
        
        for task_id in completed_tasks:
            self.current_tasks.pop(task_id, None)
    
    async def _wait_for_current_tasks(self):
        """等待所有当前任务完成."""
        if not self.current_tasks:
            return
        
        logger.info("Waiting for %d current tasks to complete...", len(self.current_tasks))
        
        # 等待所有任务完成
        await asyncio.gather(*self.current_tasks.values(), return_exceptions=True)
        self.current_tasks.clear()
        
        logger.info("All current tasks completed")
    
    async def _update_worker_status(self, status: str, current_task_id = None):
        """更新工作进程状态."""
        try:
            with SessionLocal() as db:
                worker = db.query(WorkerStatus).filter(
                    WorkerStatus.id == self.task_scheduler.worker_id
                ).first()
                
                if worker:
                    worker.status = status  # type: ignore[assignment]
                    worker.current_task_id = current_task_id  # type: ignore[assignment]
                    worker.last_heartbeat = time.time()  # type: ignore[assignment]
                    
                    if status == WorkerStatusType.IDLE and current_task_id is None:
                        worker.total_tasks_completed += 1  # type: ignore[assignment]
                    
                    db.commit()
                    
        except Exception as e:
            logger.error("Failed to update worker status: %s", str(e))
    
    def get_status(self) -> Dict[str, Any]:
        """获取调度器状态."""
        return {
            "is_running": self.is_running,
            "check_interval": self.check_interval,
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "current_tasks_count": len(self.current_tasks),
            "current_task_ids": list(self.current_tasks.keys()),
            "worker_id": self.task_scheduler.worker_id,
            "worker_stats": self.task_scheduler.get_worker_stats()
        }


# 全局调度器实例
_scheduler_instance: Optional[BackgroundTaskScheduler] = None
_scheduler_task: Optional[asyncio.Task] = None


def get_scheduler() -> BackgroundTaskScheduler:
    """获取全局调度器实例."""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = BackgroundTaskScheduler()
    return _scheduler_instance


async def start_background_scheduler():
    """启动后台调度器."""
    global _scheduler_instance, _scheduler_task
    
    scheduler = get_scheduler()
    if scheduler.is_running:
        logger.warning("Background scheduler is already running")
        return
    
    logger.info("Starting background scheduler task...")
    _scheduler_task = asyncio.create_task(scheduler.start())
    
    # 等待一小段时间确保调度器启动
    await asyncio.sleep(0.1)


async def stop_background_scheduler():
    """停止后台调度器."""
    global _scheduler_instance, _scheduler_task
    
    if _scheduler_instance:
        await _scheduler_instance.stop()
    
    if _scheduler_task and not _scheduler_task.done():
        _scheduler_task.cancel()
        try:
            await _scheduler_task
        except asyncio.CancelledError:
            pass
    
    logger.info("Background scheduler stopped")


def submit_analysis_task(
    project_name: str,
    parameters = None,
    priority: int = 0,
    created_by = None
) -> str:
    """提交分析任务到调度队列."""
    scheduler = get_scheduler()
    return scheduler.task_scheduler.create_task(
        project_name=project_name,
        task_type="analysis",
        parameters=parameters or {},
        priority=priority,
        created_by=created_by or ""
    )


def get_task_status(task_id: str) -> Optional[Dict[str, Any]]:
    """获取任务状态."""
    scheduler = get_scheduler()
    return scheduler.task_scheduler.get_task_status(task_id)


def get_tasks_by_project(project_name: str) -> list[Dict[str, Any]]:
    """获取指定项目的所有任务."""
    scheduler = get_scheduler()
    return scheduler.task_scheduler.get_tasks_by_project(project_name)


def cancel_task(task_id: str) -> bool:
    """取消任务."""
    scheduler = get_scheduler()
    return scheduler.task_scheduler.cancel_task(task_id)


def get_scheduler_status() -> Dict[str, Any]:
    """获取调度器状态."""
    scheduler = get_scheduler()
    return scheduler.get_status()
