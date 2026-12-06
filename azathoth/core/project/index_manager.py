"""
Copyright (c) 2025 yanguangshun. All rights reserved.

索引构建管理器,使用统一的日志架构和错误处理机制。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Callable, List

from azathoth.core.logging import BusinessLogger, ErrorInfo
from .indexing import IndexBuilder, IndexingConfig, IndexingResult, IndexingError


@dataclass
class IndexConfig:
    """
    索引构建配置数据类。
    
    这个配置类是Manager层的输入参数封装,简化了外部调用的复杂度。
    专注于用户最关心的核心参数,隐藏了内部实现的复杂性。
    
    Attributes:
        root: 项目根目录路径,必须是已初始化的Azathoth项目
        config_path: 可选的自定义配置文件路径,默认使用settings.yaml
        method: 索引构建方法,如"standard"等
        is_update_run: 是否为增量更新模式
        memory_profile: 是否启用内存分析
        cache: 是否启用缓存
        dry_run: 是否为干运行模式(仅验证不执行)
        skip_validation: 是否跳过配置验证
        output_dir: 可选的输出目录覆盖
        progress_callback: 可选的进度回调函数,用于UI进度显示
    """
    root: str                                      # 项目根目录
    config_path: Optional[str] = None              # 配置文件路径
    method: str = "standard"                       # 索引构建方法
    is_update_run: bool = False                    # 是否为增量更新
    memory_profile: bool = False                   # 是否启用内存分析
    cache: bool = True                             # 是否启用缓存
    dry_run: bool = False                          # 是否为干运行
    skip_validation: bool = False                  # 是否跳过验证
    output_dir: Optional[str] = None               # 输出目录覆盖
    progress_callback: Optional[Callable] = None  # 进度回调函数


@dataclass  
class IndexResult:
    """
    索引构建结果数据类。
    
    这是Manager层的统一返回格式,简化了结果处理。
    包含成功状态、执行统计和详细信息,便于UI层和API层使用。
    
    Attributes:
        success: 索引构建是否成功完成,用于快速判断操作结果
        error_message: 失败时的错误信息,CLI显示详细信息,API显示友好信息
        execution_time: 总执行时间（秒）,用于性能监控和用户体验
        request_id: 唯一的请求标识符,用于日志追踪和问题排查
        details: 详细信息字典,包含构建统计和输出文件信息
    """
    success: bool                      # 是否成功
    error_message: Optional[str] = ""  # 错误信息
    execution_time: float = 0.0        # 执行时间
    request_id: str = ""               # 请求ID
    details: Dict[str, Any] = field(default_factory=dict)


class IndexManager:
    """
    索引构建管理器,使用统一的日志架构。
    
    这个类是索引构建功能的高级管理层,在核心业务逻辑之上提供：
    1. 统一的日志架构集成,支持详细的进度跟踪和操作记录
    2. 友好的错误处理机制,提供CLI和API双重适配的错误信息
    3. 项目环境预检查,确保构建环境的准备就绪
    4. 标准化的结果格式,便于上层组件的统一处理
    5. 进度回调包装,实现多层次的状态反馈
    
    职责范围:
    - 环境准备检查: 验证项目状态和配置有效性
    - 日志系统初始化: 建立BusinessLogger实例和Request-ID
    - 配置参数验证: 检查输入参数的合理性
    - 核心构建协调: 调用底层索引构建器执行实际操作
    - 结果格式统一: 将核心结果包装为标准的Manager层格式
    - 错误分类处理: 提供针对性的错误信息和用户友好提示
    """
    
    def __init__(self):
        """
        初始化索引构建管理器。
        
        创建管理器实例,初始化内部组件。
        logger将在execute方法中根据项目路径动态创建,
        core_builder是底层业务逻辑的执行器。
        """
        self.logger = None
        self.core_builder = IndexBuilder()
    
    async def execute(self, config: IndexConfig) -> IndexResult:
        """
        执行索引构建的完整流程。
        
        这是索引构建管理器的主要入口方法,提供完整的端到端构建体验。
        整合了日志系统、进度跟踪、错误处理和结果包装,为上层提供统一的调用接口。
        
        执行阶段:
        1. 日志系统初始化: 创建BusinessLogger,设置Request-ID
        2. 配置参数验证: 检查输入参数的有效性和合理性
        3. 项目状态检查: 验证项目初始化状态和目录结构
        4. 日志目录准备: 确保日志文件的写入环境
        5. 核心构建执行: 调用底层索引构建器进行实际处理
        6. 结果统计整理: 收集构建结果和执行统计信息
        7. 结果包装返回: 将核心结果转换为Manager格式
        
        Args:
            config: Manager层的索引构建配置,包含简化的参数设置
            
        Returns:
            IndexResult: 统一格式的构建结果,包含执行状态和详细信息
        """
        start_time = time.time()
        
        try:
            # 初始化业务日志系统
            self.logger = BusinessLogger(
                "index",
                config.root,
                config.progress_callback
            )
            request_id = self.logger.get_request_id()
            
            # 记录开始
            self.logger.info(f"开始执行索引构建流程")
            self.logger.info(f"配置: root={config.root}, method={config.method}, update={config.is_update_run}")
            
            # 第1步：验证配置
            self.logger.log_progress_start("正在验证配置")
            step_start = time.time()
            self._validate_config(config)
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("配置验证完成", step_duration)
            
            # 第2步：检查项目状态
            self.logger.log_progress_start("正在检查项目设置")
            step_start = time.time()
            project_path = Path(config.root)
            
            # 检查项目是否已初始化
            settings_file = project_path / "settings.yaml"
            if not settings_file.exists():
                raise ValueError(f"项目尚未初始化: {project_path}")
                
            self.logger.info(f"项目状态检查通过: {project_path}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("项目设置检查完成", step_duration)
            
            # 第3步：创建日志目录
            self.logger.log_progress_start("正在设置日志系统")
            step_start = time.time()
            logs_dir = project_path / "logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"日志目录准备完成: {logs_dir}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("日志系统设置完成", step_duration)
            
            # 第4步：转换配置格式
            self.logger.log_progress_start("正在准备构建配置")
            step_start = time.time()
            
            # 转换为核心构建器需要的配置格式
            from azathoth.config.enums import IndexingMethod
            method_map = {
                "standard": IndexingMethod.Standard,
            }
            
            core_config = IndexingConfig(
                root=config.root,
                config_path=config.config_path,
                method=method_map.get(config.method, IndexingMethod.Standard),
                is_update_run=config.is_update_run,
                memory_profile=config.memory_profile,
                cache=config.cache,
                dry_run=config.dry_run,
                skip_validation=config.skip_validation,
                output_dir=config.output_dir
            )
            
            self.logger.info(f"配置转换完成: 方法={config.method}, 更新模式={config.is_update_run}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("构建配置准备完成", step_duration)
            
            # 第5步：设置LLM日志拦截
            self.logger.log_progress_start("正在设置LLM日志拦截")
            step_start = time.time()
            self._setup_llm_logging_interception()
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("LLM日志拦截设置完成", step_duration)
            
            # 第6步：执行核心构建逻辑
            self.logger.log_progress_start("正在运行索引构建")
            step_start = time.time()
            
            # 设置IndexBuilder的BusinessLogger
            self.core_builder.business_logger = self.logger
            
            # 调用核心构建器
            core_result = await self.core_builder.build_index(core_config)
            
            if not core_result.success:
                raise Exception(f"核心索引构建失败: {core_result.error_message}")
            
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("索引构建完成", step_duration)
            
            # 记录构建结果
            self.logger.info(f"🌟 索引构建完成:")
            self.logger.info(f"  ✓ 处理的工作流: {len(core_result.outputs)} 个")
            self.logger.info(f"  ✓ 是否有错误: {core_result.has_errors}")
            
            execution_time = time.time() - start_time
            self.logger.info(f"🎉 索引构建完成,总耗时: {execution_time:.2f} 秒")
            
            # 构建成功结果
            return IndexResult(
                success=True,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "project_path": str(project_path),
                    "method": config.method,
                    "is_update_run": config.is_update_run,
                    "outputs": core_result.outputs,
                    "has_errors": core_result.has_errors,
                    "workflow_count": len(core_result.outputs),
                    "config": {
                        "method": config.method,
                        "cache": config.cache,
                        "dry_run": config.dry_run
                    },
                    "core_result": core_result.details
                }
            )
            
        except IndexingError as e:
            # 索引构建的专门错误处理
            execution_time = time.time() - start_time
            if self.logger:
                error_info = self.logger.log_business_error(
                    e, 
                    self._get_current_step(e),
                    "索引构建过程中发生错误,请检查项目配置和输入数据"
                )
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"索引构建失败: {str(e)}",
                    friendly_message="索引构建过程中发生错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="index",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return IndexResult(
                success=False,
                error_message=error_info.detailed_message,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": "IndexingError",
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": config.root,
                    "suggestion": "请检查项目配置文件和输入数据的有效性"
                }
            )
            
        except Exception as e:
            # 通用异常的兜底处理
            execution_time = time.time() - start_time
            if self.logger:
                error_info = self.logger.log_business_error(e)
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"索引构建执行失败: {str(e)}",
                    friendly_message="索引构建过程中发生未知错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="index",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return IndexResult(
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
                    "project_path": config.root
                }
            )
    
    def _validate_config(self, config: IndexConfig) -> None:
        """
        验证配置有效性。
        
        对Manager层的配置进行基础验证,主要检查参数的合理性和逻辑一致性。
        
        Args:
            config: Manager层的索引构建配置
            
        Raises:
            ValueError: 配置参数无效时抛出,包含具体的错误描述
        """
        if not config.root:
            raise ValueError("项目根目录不能为空")
        
        # 验证路径存在
        project_path = Path(config.root)
        if not project_path.exists():
            raise ValueError(f"项目根目录不存在: {config.root}")
        
        # 验证方法参数
        valid_methods = ["standard"]
        if config.method not in valid_methods:
            raise ValueError(f"无效的索引方法: {config.method}, 支持的方法: {valid_methods}")
    
    def _get_current_step(self, exception: Exception) -> str:
        """
        根据异常类型推断当前步骤。
        
        Args:
            exception: 捕获到的异常对象
            
        Returns:
            str: 推断的当前步骤名称,用于错误日志和用户提示
        """
        exception_msg = str(exception)
        
        if "配置" in exception_msg or "config" in exception_msg:
            return "Validating configuration"
        elif "工作流" in exception_msg or "workflow" in exception_msg:
            return "Running workflows"
        elif "输出" in exception_msg or "output" in exception_msg:
            return "Writing outputs"
        elif "内存" in exception_msg or "memory" in exception_msg:
            return "Memory profiling"
        else:
            return "Unknown step"
    
    def _setup_llm_logging_interception(self) -> None:
        """
        设置LLM日志拦截,通过全局变量方式传递BusinessLogger。
        
        为了实现LLM调用的统一日志管理,需要在LLM模型创建时注入BusinessLogger。
        由于LLM模型的创建发生在多个不同的index工作流中,使用全局变量的方式
        可以确保在任何地方创建LLM时都能获取到正确的BusinessLogger实例。
        
        实现机制:
        - 在fnllm模块中设置全局BusinessLogger引用
        - 所有通过ModelManager创建的LLM实例都会自动获取这个引用
        - 实现了LLM调用日志与主业务日志的统一管理
        """
        if not self.logger:
            return
        
        # 通过全局变量方式传递BusinessLogger,这样在任何地方创建LLM时都能获取到
        import azathoth.language_model.providers.fnllm.models as fnllm_models
        
        # 在fnllm模块中设置全局BusinessLogger引用
        fnllm_models._global_business_logger = self.logger
        
        self.logger.info("🔧 LLM日志拦截系统已激活,BusinessLogger已设置为全局引用")
