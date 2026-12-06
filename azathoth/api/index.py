


"""
Copyright (c) 2025 yanguangshun. All rights reserved.

索引构建API,提供新旧两种调用方式。

新版本使用统一的核心管理器架构,推荐使用 build_index_with_core 函数：
- ✅ 统一的 BusinessLogger 日志架构
- ✅ 完整的进度追踪和错误处理
- ✅ Request-ID 跨模块追踪
- ✅ 简化的配置接口

旧版本API继续保留以兼容现有代码,但建议迁移到新版本。

WARNING: This API is under development and may undergo changes in future releases.
Backwards compatibility is not guaranteed at this time.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional, Callable

from azathoth.core.logging import BusinessLogger

from azathoth.callbacks.reporting import create_pipeline_reporter
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import IndexingMethod
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.run.run_pipeline import run_pipeline
from azathoth.index.run.utils import create_callback_chain
from azathoth.index.typing.pipeline_run_result import PipelineRunResult
from azathoth.index.typing.workflow import WorkflowFunction
from azathoth.index.workflows.factory import PipelineFactory
from azathoth.logger.base import ProgressLogger
from azathoth.logger.null_progress import NullProgressLogger

log = logging.getLogger(__name__)


def _estimate_progress_from_step(step_name: str, phase: str) -> Optional[float]:
    """
    根据步骤名称和阶段估算进度值。
    
    Args:
        step_name: 步骤名称
        phase: 阶段 ('start' 或 'complete')
    
    Returns:
        进度值 (0.0-1.0) 或 None
    """
    # 步骤到进度的映射 (开始进度, 完成进度)
    step_progress_map = {
        # API层步骤
        'Importing core modules': (0.0, 0.05),
        'Creating index manager': (0.05, 0.10),
        'Building configuration': (0.10, 0.15),
        'Executing core index building': (0.15, 0.95),
        'Converting result to API format': (0.95, 1.0),
        
        # 核心业务层步骤
        '正在验证配置': (0.15, 0.17),
        'config验证完成': (0.17, 0.17),
        '正在检查项目设置': (0.17, 0.20),
        '项目设置检查完成': (0.20, 0.20),
        '正在设置日志系统': (0.20, 0.23),
        '日志系统设置完成': (0.23, 0.23),
        '正在准备构建配置': (0.23, 0.27),
        '构建配置准备完成': (0.27, 0.27),
        '正在设置LLM日志拦截': (0.27, 0.30),
        'LLM日志拦截设置完成': (0.30, 0.30),
        '正在运行索引构建': (0.30, 0.90),
        '索引构建完成': (0.90, 0.90),
        
        # 工作流进度（动态映射，在30%-90%之间）
        '工作流 1': (0.30, 0.35),
        '工作流 2': (0.35, 0.40),
        '工作流 3': (0.40, 0.45),
        '工作流 4': (0.45, 0.50),
        '工作流 5': (0.50, 0.55),
        '工作流 6': (0.55, 0.60),
        '工作流 7': (0.60, 0.65),
        '工作流 8': (0.65, 0.70),
        '工作流 9': (0.70, 0.75),
        '工作流 10': (0.75, 0.80),
        '工作流 11': (0.80, 0.85),
        '工作流 12': (0.85, 0.90),
    }
    
    # 特殊处理工作流进度
    if step_name.startswith('工作流 ') and '/' in step_name:
        # 解析 "工作流 3/12: create_final_entities" 格式
        try:
            parts = step_name.split(':')[0].strip()  # 取冒号前部分
            workflow_part = parts.split()[1]  # 取 "3/12" 部分
            current, total = map(int, workflow_part.split('/'))
            
            # 工作流进度在30%-90%之间
            base_progress = 0.30
            workflow_range = 0.60
            
            if phase == 'start':
                return base_progress + (workflow_range * (current - 1) / total)
            elif phase == 'complete':
                return base_progress + (workflow_range * current / total)
        except (ValueError, IndexError):
            pass
    
    if step_name in step_progress_map:
        start_progress, complete_progress = step_progress_map[step_name]
        if phase == 'start':
            return start_progress
        elif phase == 'complete':
            return complete_progress
    
    return None


async def build_index(
    config: GraphRagConfig,
    method: IndexingMethod = IndexingMethod.Standard,
    is_update_run: bool = False,
    memory_profile: bool = False,
    callbacks: list[WorkflowCallbacks] | None = None,
    progress_logger: ProgressLogger | None = None,
) -> list[PipelineRunResult]:
    """Run the pipeline with the given configuration.

    Parameters
    ----------
    config : GraphRagConfig
        The configuration.
    method : IndexingMethod default=IndexingMethod.Standard
        Styling of indexing to perform (full LLM, NLP + LLM, etc.).
    memory_profile : bool
        Whether to enable memory profiling.
    callbacks : list[WorkflowCallbacks] | None default=None
        A list of callbacks to register.
    progress_logger : ProgressLogger | None default=None
        The progress logger.

    Returns
    -------
    list[PipelineRunResult]
        The list of pipeline run results
    """
    logger = progress_logger or NullProgressLogger()
    # create a pipeline reporter and add to any additional callbacks
    callbacks = callbacks or []
    callbacks.append(create_pipeline_reporter(config.reporting, None))

    workflow_callbacks = create_callback_chain(callbacks, logger)

    outputs: list[PipelineRunResult] = []

    if memory_profile:
        log.warning("New pipeline does not yet support memory profiling.")

    pipeline = PipelineFactory.create_pipeline(config, method, is_update_run)

    workflow_callbacks.pipeline_start(pipeline.names())

    async for output in run_pipeline(
        pipeline,
        config,
        callbacks=workflow_callbacks,
        logger=logger,
        is_update_run=is_update_run,
    ):
        outputs.append(output)
        if output.errors and len(output.errors) > 0:
            logger.error(output.workflow)
        else:
            logger.success(output.workflow)
        logger.info(str(output.result))

    workflow_callbacks.pipeline_end(outputs)
    return outputs


async def build_index_with_core(
    root: str,
    *,
    config_path: Optional[str] = None,
    method: str = "standard",
    is_update_run: bool = False,
    memory_profile: bool = False,
    cache: bool = True,
    dry_run: bool = False,
    skip_validation: bool = False,
    output_dir: Optional[str] = None,
    progress_callback: Optional[Callable] = None,
) -> Dict[str, Any]:
    """
    [推荐] 使用核心业务层进行索引构建的API适配器函数。
    
    这个函数作为Web API和核心业务层之间的适配器，
    提供更友好的API接口和完整的日志架构支持。
    
    相比旧版本API的优势：
    - ✅ 统一的 BusinessLogger 日志架构
    - ✅ Request-ID 追踪和进度回调
    - ✅ 友好的错误处理和分级提示
    - ✅ 项目状态验证和环境检查
    - ✅ 标准化的结果格式
    
    Args:
        root: 项目根目录路径（对应命令行 --root 参数）
        config_path: 可选的自定义配置文件路径
        method: 索引构建方法（"standard"等）
        is_update_run: 是否为增量更新模式
        memory_profile: 是否启用内存分析
        cache: 是否启用缓存
        dry_run: 是否为干运行模式
        skip_validation: 是否跳过配置验证
        output_dir: 可选的输出目录覆盖
        progress_callback: 可选的进度回调函数，用于UI进度显示
        
    Returns:
        Dict[str, Any]: 包含构建结果的字典
        {
            "success": bool,
            "error_message": str,
            "execution_time": float,
            "request_id": str,
            "details": dict,
        }
    """
    start_time = time.time()
    logger = None
    
    try:
        # 初始化API层日志系统
        logger = BusinessLogger("index", root)
        
        # 记录API请求开始
        logger.info("==========API层: 索引构建请求==========")
        logger.info(f"接收索引构建请求: root={root}, method={method}")
        logger.log_technical_detail(f"API参数: 更新模式={is_update_run}, 内存分析={memory_profile}")
        logger.log_technical_detail(f"缓存={cache}, 干运行={dry_run}, 跳过验证={skip_validation}")
        
        # 导入核心业务层
        logger.log_progress_start("Importing core modules")
        step_start = time.time()
        from azathoth.core.project import IndexManager, IndexConfig
        step_duration = time.time() - step_start
        logger.log_progress_complete("Importing core modules", step_duration)
        
        # 创建索引管理器
        logger.log_progress_start("Creating index manager")
        step_start = time.time()
        manager = IndexManager()
        step_duration = time.time() - step_start
        logger.log_progress_complete("Creating index manager", step_duration)
        
        # 构建配置
        logger.log_progress_start("Building configuration")
        step_start = time.time()
        
        # 包装progress_callback以适配BusinessLogger的格式
        wrapped_progress_callback = None
        if progress_callback:
            def wrapped_progress_callback(progress_info: dict):
                """
                适配器函数，将BusinessLogger的字典格式转换为API期望的格式。
                
                BusinessLogger传递: {"step": "...", "status": "...", "message": "..."}
                API期望: progress_callback(message: str, progress: float = None)
                """
                message = progress_info.get('message', '')
                status = progress_info.get('status', '')
                step = progress_info.get('step', '')
                
                # 根据状态计算大致进度
                progress_value = None
                if status == 'starting':
                    # 可以基于步骤名称推算进度
                    progress_value = _estimate_progress_from_step(step, 'start')
                elif status == 'completed':
                    progress_value = _estimate_progress_from_step(step, 'complete')
                
                # 调用原始的progress_callback
                progress_callback(message, progress_value)
        
        config = IndexConfig(
            root=root,
            config_path=config_path,
            method=method,
            is_update_run=is_update_run,
            memory_profile=memory_profile,
            cache=cache,
            dry_run=dry_run,
            skip_validation=skip_validation,
            output_dir=output_dir,
            progress_callback=wrapped_progress_callback,
        )
        logger.log_config_detail(f"配置构建完成: 方法={config.method}, 输出目录={config.output_dir}")
        step_duration = time.time() - step_start
        logger.log_progress_complete("Building configuration", step_duration)
        
        # 执行索引构建
        logger.log_progress_start("Executing core index building")
        logger.info(f"调用核心业务层执行{method}索引构建...")
        step_start = time.time()
        result = await manager.execute(config)
        step_duration = time.time() - step_start
        logger.log_progress_complete("Executing core index building", step_duration)
        
        # 转换结果为API格式
        logger.log_progress_start("Converting result to API format")
        step_start = time.time()
        
        if result.success:
            workflow_count = result.details.get('workflow_count', 0)
            logger.info(f"索引构建成功")
            logger.log_technical_detail(f"处理的工作流数量: {workflow_count}")
            logger.log_technical_detail(f"Request-ID: {result.request_id}, 执行时间: {result.execution_time:.2f}s")
            
            api_result = {
                "success": True,
                "message": f"索引构建成功,共处理 {workflow_count} 个工作流",
                "execution_time": result.execution_time,
                "request_id": result.request_id,
                "details": result.details,
            }
            
            step_duration = time.time() - step_start
            logger.log_progress_complete("Converting result to API format", step_duration)
            
            total_time = time.time() - start_time
            logger.info(f"==========API层: 索引构建成功完成 (总耗时: {total_time:.2f}s)==========")
            
            return api_result
        
        logger.warning(f"核心索引构建失败: {result.error_message}")
        logger.log_technical_detail(f"Request-ID: {result.request_id}, 错误详情: {result.details}")
        
        api_result = {
            "success": False,
            "message": f"索引构建失败: {result.error_message}",
            "error_message": result.error_message,
            "execution_time": result.execution_time,
            "request_id": result.request_id,
            "details": result.details,
        }
        
        step_duration = time.time() - step_start
        logger.log_progress_complete("Converting result to API format", step_duration)
        
        total_time = time.time() - start_time
        logger.warning(f"==========API层: 索引构建失败 (总耗时: {total_time:.2f}s)==========")
        
        return api_result
            
    except ImportError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Importing core modules")
            logger.error(f"==========API层: 导入失败 (总耗时: {execution_time:.2f}s)==========")
        return {
            "success": False,
            "message": f"核心模块导入失败: {e!s}",
            "error_message": f"核心模块导入失败: {e!s}",
            "execution_time": execution_time,
            "request_id": "unknown",
            "details": {"error_type": type(e).__name__},
        }
    except (ValueError, TypeError) as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Parameter validation")
            logger.error(f"==========API层: 参数错误 (总耗时: {execution_time:.2f}s)==========")
        return {
            "success": False,
            "message": f"参数配置错误: {e!s}",
            "error_message": f"参数配置错误: {e!s}",
            "execution_time": execution_time,
            "request_id": "unknown",
            "details": {"error_type": type(e).__name__},
        }
    except OSError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "File system operation")
            logger.error(f"==========API层: 文件系统错误 (总耗时: {execution_time:.2f}s)==========")
        return {
            "success": False,
            "message": f"文件系统错误: {e!s}",
            "error_message": f"文件系统错误: {e!s}",
            "execution_time": execution_time,
            "request_id": "unknown",
            "details": {"error_type": type(e).__name__},
        }
    except RuntimeError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Runtime execution")
            logger.error(f"==========API层: 运行时错误 (总耗时: {execution_time:.2f}s)==========")
        return {
            "success": False,
            "message": f"运行时错误: {e!s}",
            "error_message": f"运行时错误: {e!s}",
            "execution_time": execution_time,
            "request_id": "unknown",
            "details": {"error_type": type(e).__name__},
        }


def register_workflow_function(name: str, workflow: WorkflowFunction):
    """Register a custom workflow function. You can then include the name in the settings.yaml workflows list."""
    PipelineFactory.register(name, workflow)
