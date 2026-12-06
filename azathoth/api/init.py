"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供项目初始化的API接口,直接调用核心业务层,不依赖CLI模块.

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-07
"""

import time
from pathlib import Path
from typing import Any

from azathoth.core.logging import BusinessLogger


async def init_project_with_core(
    project_path: str,
    *,
    force: bool = False,
) -> dict[str, Any]:
    """
    使用核心业务层进行项目初始化的API适配器函数.
    
    这个函数作为Web API和核心业务层之间的适配器.
    提供更友好的API接口和错误处理.
    
    Args:
        project_path: 项目根目录路径(对应命令行 --root 参数)
        force: 是否强制初始化,覆盖已存在的文件(对应命令行 --force 参数)
        
    Returns
    -------
        dict: 包含初始化结果的字典
        {
            "success": bool,
            "message": str,
            "project_path": str,
            "created_files": list[str],
            "execution_time": float,
            "details": dict,
            "error_message": str  # 仅在失败时存在
        }
    """
    start_time = time.time()
    logger = None
    
    try:
        # 初始化API层日志
        logger = BusinessLogger("init", project_path)
        
        # 记录API请求开始
        logger.info("==========API层: 项目初始化请求==========")
        logger.info(f"接收初始化请求: project_path={project_path}, force={force}")
        
        # 记录参数验证
        logger.log_technical_detail(f"API参数验证: 路径类型={type(project_path)}, 强制模式={force}")
        
        # 导入核心业务层
        logger.log_progress_start("Importing core modules")
        step_start = time.time()
        from azathoth.core.project import (
            InitConfig,
            InitManager,
        )
        step_duration = time.time() - step_start
        logger.log_progress_complete("Importing core modules", step_duration)
        
        # 创建初始化器
        logger.log_progress_start("Creating init manager")
        step_start = time.time()
        initializer = InitManager()
        step_duration = time.time() - step_start
        logger.log_progress_complete("Creating init manager", step_duration)
        
        # 构建配置
        logger.log_progress_start("Building configuration")
        step_start = time.time()
        config = InitConfig(
            project_path=Path(project_path),
            force=force,
        )
        logger.log_config_detail(f"配置构建完成: path={config.project_path}, force={config.force}")
        step_duration = time.time() - step_start
        logger.log_progress_complete("Building configuration", step_duration)
        
        # 执行初始化
        logger.log_progress_start("Executing core initialization")
        logger.info(f"调用核心业务层执行初始化...")
        step_start = time.time()
        result = await initializer.execute(config)
        step_duration = time.time() - step_start
        logger.log_progress_complete("Executing core initialization", step_duration)
        
        # 转换结果为API格式
        logger.log_progress_start("Converting result to API format")
        step_start = time.time()
        
        if result.success:
            logger.info(f"核心初始化成功, 创建了 {len(result.details.get('created_files', []))} 个文件")
            logger.log_technical_detail(f"Request-ID: {result.request_id}, 执行时间: {result.execution_time:.2f}s")
            
            api_result = {
                "success": True,
                "message": f"项目初始化成功: {result.details['project_path']}",
                "project_path": str(result.details['project_path']),
                "created_files": result.details['created_files'],
                "execution_time": result.execution_time,
                "details": result.details,
            }
            
            step_duration = time.time() - step_start
            logger.log_progress_complete("Converting result to API format", step_duration)
            
            total_time = time.time() - start_time
            logger.info(f"==========API层: 项目初始化成功完成 (总耗时: {total_time:.2f}s)==========")
            
            return api_result
        
        logger.warning(f"核心初始化失败: {result.error_message}")
        logger.log_technical_detail(f"Request-ID: {result.request_id}, 错误详情: {result.details}")
        
        api_result = {
            "success": False,
            "message": f"项目初始化失败: {result.error_message}",
            "project_path": str(result.details.get('project_path', project_path)),
            "created_files": result.details.get('created_files', []),
            "error_message": result.error_message,
            "execution_time": result.execution_time,
            "details": result.details,
        }
        
        step_duration = time.time() - step_start
        logger.log_progress_complete("Converting result to API format", step_duration)
        
        total_time = time.time() - start_time
        logger.warning(f"==========API层: 项目初始化失败 (总耗时: {total_time:.2f}s)==========")
        
        return api_result
            
    except ImportError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Importing core modules")
            logger.error(f"==========API层: 导入失败 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "message": f"核心模块导入失败: {e!s}",
            "project_path": project_path,
            "created_files": [],
            "error_message": f"核心模块导入失败: {e!s}",
            "execution_time": execution_time,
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
            "project_path": project_path,
            "created_files": [],
            "error_message": f"参数配置错误: {e!s}",
            "execution_time": execution_time,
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
            "project_path": project_path,
            "created_files": [],
            "error_message": f"文件系统错误: {e!s}",
            "execution_time": execution_time,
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
            "project_path": project_path,
            "created_files": [],
            "error_message": f"运行时错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }


def check_project_status_with_core(
    project_path: str,
) -> dict[str, Any]:
    """
    使用核心业务层检查项目状态的API适配器函数.
    
    Args:
        project_path: 项目根目录路径
        
    Returns
    -------
        dict: 包含状态检查结果的字典
        {
            "success": bool,
            "initialized": bool,
            "project_path": str,
            "existing_files": list[str],
            "missing_files": list[str],
            "execution_time": float,
            "details": dict,
            "error_message": str  # 仅在失败时存在
        }
    """
    start_time = time.time()
    logger = None
    
    try:
        # 初始化API层日志
        logger = BusinessLogger("init", project_path)
        
        # 记录API请求开始
        logger.info("==========API层: 项目状态检查请求==========")
        logger.info(f"接收状态检查请求: project_path={project_path}")
        
        # 导入核心业务层
        logger.log_progress_start("Importing core modules")
        step_start = time.time()
        from azathoth.core.project import ProjectInitializer
        step_duration = time.time() - step_start
        logger.log_progress_complete("Importing core modules", step_duration)
        
        # 创建初始化器
        logger.log_progress_start("Creating project initializer")
        step_start = time.time()
        initializer = ProjectInitializer()
        step_duration = time.time() - step_start
        logger.log_progress_complete("Creating project initializer", step_duration)
        
        # 执行状态检查
        logger.log_progress_start("Checking project status")
        logger.info(f"调用核心业务层检查项目状态...")
        step_start = time.time()
        result = initializer.check_project_status(Path(project_path))
        step_duration = time.time() - step_start
        logger.log_progress_complete("Checking project status", step_duration)
        
        # 转换结果为API格式
        logger.log_progress_start("Converting result to API format")
        step_start = time.time()
        
        execution_time = time.time() - start_time
        
        if result.success:
            is_initialized = result.details.get("initialized", False)
            existing_count = len(result.existing_files)
            missing_count = len(result.details.get("missing_files", []))
            
            logger.info(f"项目状态检查成功: {'已初始化' if is_initialized else '未初始化'}")
            logger.log_technical_detail(f"现有文件: {existing_count} 个, 缺失文件: {missing_count} 个")
            
            api_result = {
                "success": True,
                "initialized": is_initialized,
                "project_path": str(result.project_path),
                "existing_files": result.existing_files,
                "missing_files": result.details.get("missing_files", []),
                "execution_time": execution_time,
                "details": result.details,
            }
            
            step_duration = time.time() - step_start
            logger.log_progress_complete("Converting result to API format", step_duration)
            logger.info(f"==========API层: 项目状态检查成功完成 (总耗时: {execution_time:.2f}s)==========")
            
            return api_result
        
        logger.warning(f"项目状态检查失败: {result.error_message}")
        
        api_result = {
            "success": False,
            "initialized": False,
            "project_path": str(result.project_path),
            "existing_files": result.existing_files,
            "missing_files": result.details.get("missing_files", []),
            "error_message": result.error_message,
            "execution_time": execution_time,
            "details": result.details,
        }
        
        step_duration = time.time() - step_start
        logger.log_progress_complete("Converting result to API format", step_duration)
        logger.warning(f"==========API层: 项目状态检查失败 (总耗时: {execution_time:.2f}s)==========")
        
        return api_result
            
    except ImportError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Importing core modules")
            logger.error(f"==========API层: 导入失败 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "initialized": False,
            "project_path": project_path,
            "existing_files": [],
            "missing_files": [],
            "error_message": f"核心模块导入失败: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except (ValueError, TypeError) as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Parameter validation")
            logger.error(f"==========API层: 参数错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "initialized": False,
            "project_path": project_path,
            "existing_files": [],
            "missing_files": [],
            "error_message": f"参数配置错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except OSError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "File system operation")
            logger.error(f"==========API层: 文件系统错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "initialized": False,
            "project_path": project_path,
            "existing_files": [],
            "missing_files": [],
            "error_message": f"文件系统错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }
    except RuntimeError as e:
        execution_time = time.time() - start_time
        if logger:
            error_info = logger.log_business_error(e, "Runtime execution")
            logger.error(f"==========API层: 运行时错误 (总耗时: {execution_time:.2f}s)==========")
            
        return {
            "success": False,
            "initialized": False,
            "project_path": project_path,
            "existing_files": [],
            "missing_files": [],
            "error_message": f"运行时错误: {e!s}",
            "execution_time": execution_time,
            "details": {"error_type": type(e).__name__},
        }