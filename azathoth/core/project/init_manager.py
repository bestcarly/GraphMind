"""
Copyright (c) 2025 yanguangshun. All rights reserved.

项目初始化管理器,使用统一的日志架构和错误处理机制。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Any, Callable
from collections.abc import Mapping

from azathoth.core.logging import BusinessLogger, ErrorInfo
from .initialization import ProjectInitializer, ProjectAlreadyExistsError, InitializationResult


@dataclass
class InitConfig:
    """
    项目初始化配置数据类。
    
    这个配置类是Manager层的输入参数封装,简化了外部调用的复杂度。
    专注于用户最关心的核心参数,隐藏了内部实现的复杂性。
    
    Attributes:
        project_path: 项目根目录路径,将成为新Azathoth项目的根目录
        force: 是否强制初始化,True时会覆盖已存在的项目文件
        progress_callback: 可选的进度回调函数,用于UI进度显示和实时反馈
    """
    project_path: str                                      # 项目根目录
    force: bool = False                            # 是否强制初始化
    progress_callback: Optional[Callable] | None = None  # 进度回调函数


@dataclass  
class InitResult:
    """
    项目初始化结果数据类。
    
    这是Manager层的统一返回格式,简化了结果处理。
    包含成功状态、执行统计和详细信息,便于UI层和API层使用。
    
    Attributes:
        success: 初始化是否成功完成,用于快速判断操作结果
        error_message: 失败时的错误信息,CLI显示详细信息,API显示友好信息
        execution_time: 总执行时间（秒）,用于性能监控和用户体验
        request_id: 唯一的请求标识符,用于日志追踪和问题排查
        details: 详细信息字典,包含创建的文件列表和执行统计
    """
    success: bool                      # 是否成功
    error_message: str | None = ""  # 错误信息
    execution_time: float = 0.0        # 执行时间
    request_id: str = ""               # 请求ID
    details: dict[str, Any] = field(default_factory=dict)


class InitManager:
    """
    项目初始化管理器,使用统一的日志架构。
    
    这个类是项目初始化功能的高级管理层,在核心业务逻辑之上提供：
    1. 统一的日志架构集成,支持详细的进度跟踪和操作记录
    2. 友好的错误处理机制,提供CLI和API双重适配的错误信息
    3. 项目环境预检查,确保初始化环境的准备就绪
    4. 标准化的结果格式,便于上层组件的统一处理
    5. 进度回调包装,实现多层次的状态反馈
    
    职责范围:
    - 环境准备检查: 验证目标路径的可用性和权限
    - 日志系统初始化: 建立BusinessLogger实例和Request-ID
    - 项目状态验证: 检查是否已存在项目,处理强制模式
    - 目录结构准备: 确保必要的目录存在（包括日志目录）
    - 核心初始化协调: 调用底层初始化器执行实际操作
    - 结果格式统一: 将核心结果包装为标准的Manager层格式
    - 错误分类处理: 提供针对性的错误信息和用户友好提示
    
    设计模式:
    - 外观模式: 为复杂的初始化流程提供简化的接口
    - 装饰器模式: 在核心业务逻辑上添加日志和错误处理
    - 策略模式: 根据force参数采用不同的初始化策略
    """
    
    def __init__(self):
        """
        初始化项目初始化管理器。
        
        创建管理器实例,初始化内部组件。
        logger将在execute方法中根据项目路径动态创建,
        core_initializer是底层业务逻辑的执行器。
        """
        self.logger = None
        self.core_initializer = None
    
    async def execute(self, config: InitConfig) -> InitResult:
        """
        执行项目初始化的完整流程。
        
        这是初始化管理器的主要入口方法,提供完整的端到端初始化体验。
        整合了日志系统、进度跟踪、错误处理和结果包装,为上层提供统一的调用接口。
        
        执行阶段:
        1. 日志系统初始化: 创建BusinessLogger,设置Request-ID
        2. 配置参数验证: 检查输入参数的有效性和合理性
        3. 项目状态检查: 验证目标路径状态,处理已存在的项目
        4. 目录环境准备: 创建项目根目录和日志目录
        5. 核心初始化执行: 调用底层初始化器创建项目文件
        6. 结果统计整理: 收集创建文件和执行统计信息
        7. 结果包装返回: 将核心结果转换为Manager格式
        
        错误处理策略:
        - ProjectAlreadyExistsError: 项目已存在的特殊处理,提供强制模式建议
        - 通用Exception: 未预期错误的兜底处理,记录详细信息
        - 错误分级: CLI返回详细技术信息,API返回用户友好信息
        
        Args:
            config: Manager层的初始化配置,包含路径和选项设置
            
        Returns:
            InitResult: 统一格式的初始化结果,包含执行状态和详细信息
        """
        start_time = time.time()
        
        try:
            # 初始化业务日志系统
            # 创建专门的BusinessLogger实例,支持进度跟踪和详细记录
            self.logger = BusinessLogger(
                "init",
                config.project_path,
                config.progress_callback
            )
            request_id = self.logger.get_request_id()
            
            # 创建Core层初始化器并传递logger实例
            self.core_initializer = ProjectInitializer(self.logger)
            
            # 记录开始
            self.logger.info(f"开始执行项目初始化流程")
            self.logger.info(f"配置: project_path={config.project_path}, force={config.force}")
            
            # 第1步：验证配置
            # 对Manager层配置进行基础验证,确保参数合理性
            self.logger.log_progress_start("Validating configuration")
            step_start = time.time()
            self._validate_config(config)
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("Validating configuration", step_duration)
            
            # 第2步：检查项目状态
            # 验证目标路径的状态,处理已存在项目的情况
            self.logger.log_progress_start("Checking project status")
            step_start = time.time()
            project_path = Path(config.project_path)
            
            # 检查是否已存在
            settings_file = project_path / "settings.yaml"
            if settings_file.exists() and not config.force:
                self.logger.warning(f"项目已存在: {project_path}")
                self.logger.info("使用 force=True 可以强制重新初始化")
            
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("Checking project status", step_duration)
            
            # 第3步：创建项目目录
            # 确保项目根目录存在,为后续文件创建做准备
            self.logger.log_progress_start("Creating project directory")
            step_start = time.time()
            if not project_path.exists():
                project_path.mkdir(parents=True, exist_ok=True)
                self.logger.info(f"创建项目目录: {project_path}")
            else:
                self.logger.info(f"项目目录已存在: {project_path}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("Creating project directory", step_duration)
            
            # 第4步：创建日志目录
            # 建立日志文件的存储环境,确保后续操作能够正确记录
            self.logger.log_progress_start("Creating logs directory")
            step_start = time.time()
            logs_dir = project_path / "logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"创建日志目录: {logs_dir}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("Creating logs directory", step_duration)
            
            # 第5步：执行核心初始化逻辑
            # 调用底层的ProjectInitializer进行实际的文件创建
            self.logger.log_progress_start("Initializing project files")
            step_start = time.time()
            
            # 调用核心业务层
            core_result = self.core_initializer.initialize(project_path, config.force)
            
            if not core_result.success:
                raise Exception(f"核心初始化失败: {core_result.error_message}")
            
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("Initializing project files", step_duration)
            
            # 记录创建的文件
            # 提供详细的成功结果摘要,便于用户了解初始化成果
            self.logger.info(f"项目初始化完成,创建了 {len(core_result.created_files)} 个文件:")
            for file_name in core_result.created_files:
                self.logger.info(f"  ✓ {file_name}")
            
            execution_time = time.time() - start_time
            self.logger.info(f"项目初始化完成,总耗时: {execution_time:.2f} 秒")
            
            # 构建成功结果
            # 将核心层的结果包装为Manager层的统一格式
            return InitResult(
                success=True,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "project_path": str(project_path),
                    "created_files": core_result.created_files,
                    "existing_files": core_result.existing_files,
                    "total_files_created": len(core_result.created_files),
                    "force_mode": config.force,
                    "core_result": core_result.details
                }
            )
            
        except ProjectAlreadyExistsError as e:
            # 项目已存在的特殊错误处理
            # 这类错误是预期的业务场景,需要提供明确的解决方案建议
            execution_time = time.time() - start_time
            if self.logger:
                # 使用新的错误处理机制
                error_info = self.logger.log_business_error(
                    e, 
                    "Checking project status",
                    "项目已存在,请使用强制模式重新初始化"
                )
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"项目已存在: {str(e)}",
                    friendly_message="项目已存在,请使用强制模式重新初始化",
                    exception_type=type(e).__name__,
                    module_name="init",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return InitResult(
                success=False,
                error_message=error_info.detailed_message,  # CLI返回详细信息
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": "ProjectAlreadyExistsError",
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,  # API返回友好信息
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": config.project_path,
                    "suggestion": "使用 force=True 可以强制重新初始化"
                }
            )
            
        except Exception as e:
            # 通用异常的兜底处理
            # 处理所有未预期的错误,提供完整的诊断信息
            execution_time = time.time() - start_time
            if self.logger:
                # 使用新的错误处理机制
                error_info = self.logger.log_business_error(e)
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"项目初始化执行失败: {str(e)}",
                    friendly_message="项目初始化过程中发生未知错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="init",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return InitResult(
                success=False,
                error_message=error_info.detailed_message,  # CLI返回详细信息
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": type(e).__name__,
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,  # API返回友好信息
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": config.project_path
                }
            )
    
    def _validate_config(self, config: InitConfig) -> None:
        """
        验证配置有效性。
        
        对Manager层的配置进行基础验证,主要检查参数的合理性和路径的有效性。
        这里的验证相对宽松,主要是为了提前发现明显的配置错误。
        更详细的验证会在Core层的初始化过程中进行。
        
        验证项目:
        - 必需参数的存在性检查
        - 路径格式的基本验证
        - 父目录的创建权限检查
        - 路径冲突的预防检查
        
        Args:
            config: Manager层的初始化配置
            
        Raises:
            ValueError: 配置参数无效时抛出,包含具体的错误描述
        """
        if not config.project_path:
            raise ValueError("项目根目录不能为空")
        
        # 验证路径格式
        try:
            project_path = Path(config.project_path)
            # 尝试创建父目录来验证路径有效性
            if not project_path.parent.exists():
                project_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ValueError(f"项目路径无效: {config.project_path}, 错误: {str(e)}")
    
    async def check_project_status(self, project_path: str) -> InitResult:
        """
        检查项目初始化状态。
        
        分析指定路径的项目初始化状态,检查所有必需文件的存在性。
        这个方法是只读操作,不会修改任何文件,仅用于状态诊断。
        
        使用场景:
        - 初始化前检查: 确定目标路径的当前状态
        - 项目健康诊断: 验证已有项目的完整性
        - 迁移前验证: 确认项目结构的标准性
        - 故障排除: 识别缺失的关键文件
        
        检查范围:
        - 核心配置文件的存在性（settings.yaml, .env）
        - 提示词文件的完整性（所有必需的.txt文件）
        - 目录结构的标准性
        - 初始化状态的综合判断
        
        Args:
            project_path: 项目根目录路径
            
        Returns:
            InitResult: 项目状态信息,包含详细的文件统计和状态分析
        """
        start_time = time.time()
        
        try:
            # 初始化日志系统
            self.logger = BusinessLogger("init", project_path)
            request_id = self.logger.get_request_id()
            
            # 创建Core层初始化器并传递logger实例
            if not self.core_initializer:
                self.core_initializer = ProjectInitializer(self.logger)
            
            self.logger.info(f"检查项目状态: {project_path}")
            
            # 调用核心业务层检查状态
            core_result = self.core_initializer.check_project_status(Path(project_path))
            
            execution_time = time.time() - start_time
            
            is_initialized = core_result.details.get("initialized", False)
            missing_files = core_result.details.get("missing_files", [])
            
            self.logger.info(f"项目状态检查完成: {'已初始化' if is_initialized else '未初始化'}")
            self.logger.info(f"现有文件: {len(core_result.existing_files)} 个")
            self.logger.info(f"缺失文件: {len(missing_files)} 个")
            
            return InitResult(
                success=True,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "initialized": is_initialized,
                    "project_path": str(project_path),
                    "existing_files": core_result.existing_files,
                    "missing_files": missing_files,
                    "total_existing": len(core_result.existing_files),
                    "total_missing": len(missing_files)
                }
            )
            
        except Exception as e:
            # 状态检查过程中的异常处理
            execution_time = time.time() - start_time
            if self.logger:
                error_info = self.logger.log_business_error(e, "Checking project status")
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"项目状态检查失败: {str(e)}",
                    friendly_message="项目状态检查过程中发生错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="init",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return InitResult(
                success=False,
                error_message=error_info.detailed_message,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": type(e).__name__,
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": project_path
                }
            ) 