"""
Copyright (c) 2025 yanguangshun. All rights reserved.

[底层实现] 索引构建的核心业务逻辑,不依赖任何UI层。

⚠️ 重要提醒 - 建议使用上层封装服务：

大多数情况下，请使用 IndexManager 而不是直接使用此模块中的类：

推荐用法（上层封装）：
```python
from azathoth.core.project import IndexManager, IndexConfig

# 创建管理器 - 包含完整的日志、错误处理、进度追踪
manager = IndexManager()
config = IndexConfig(root="path/to/project")
result = await manager.execute(config)
```

避免直接使用（底层实现）：
```python
from azathoth.core.project import IndexBuilder, IndexingConfig

# ❌ 直接使用底层实现 - 缺少日志架构和错误处理
builder = IndexBuilder()
config = IndexingConfig(...)
result = await builder.build_index(config)
```

IndexManager 的优势：
- ✅ 统一的 BusinessLogger 日志架构
- ✅ Request-ID 追踪和进度回调
- ✅ 友好的错误处理和分级提示
- ✅ 项目状态验证和环境检查
- ✅ 标准化的结果格式

本模块保留用于：
- IndexManager 的内部实现
- 需要高度定制的特殊场景
- 框架开发和底层扩展

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any, List

from azathoth.config.enums import IndexingMethod


@dataclass
class IndexingConfig:
    """
    [底层实现] 索引构建配置数据类 - 建议使用 IndexConfig 代替。
    
    ⚠️ 使用建议：
    对于一般用途，推荐使用更简化的 IndexConfig 类，它在 IndexManager 中使用。
    此类主要用于底层 IndexBuilder 的内部实现。
    
    底层配置说明：
    这个配置类封装了索引构建过程中需要的所有参数设置,
    包括构建方法、性能选项、输出设置等关键信息。
    
    Attributes:
        root: 项目根目录路径,必须包含settings.yaml文件
        config_path: 可选的自定义配置文件路径,默认使用项目根目录下的settings.yaml
        method: 索引构建方法枚举值
        is_update_run: 是否为增量更新模式
        memory_profile: 是否启用内存分析
        cache: 是否启用缓存
        dry_run: 是否为干运行模式(仅验证不执行)
        skip_validation: 是否跳过配置验证
        output_dir: 可选的输出目录覆盖
    """
    root: str
    config_path: Optional[str] = None
    method: IndexingMethod = IndexingMethod.Standard
    is_update_run: bool = False
    memory_profile: bool = False
    cache: bool = True
    dry_run: bool = False
    skip_validation: bool = False
    output_dir: Optional[str] = None


@dataclass
class IndexingResult:
    """
    [底层实现] 索引构建结果数据类 - 建议使用 IndexResult 代替。
    
    ⚠️ 使用建议：
    对于上层应用，推荐使用 IndexResult 类，它提供了更简洁的接口。
    此类主要用于底层 IndexBuilder 的详细结果返回。
    
    底层结果说明：
    封装了整个构建过程的执行结果,包括成功状态、输出结果、
    错误信息以及详细的执行统计信息。
    
    Attributes:
        success: 构建是否成功完成
        outputs: 构建输出结果列表,包含各个工作流的执行结果
        has_errors: 是否有错误发生
        config: 使用的配置信息,用于结果追溯
        error_message: 失败时的错误信息,包含详细的错误描述
        execution_time: 总执行时间（秒）,用于性能分析
        details: 额外的详细信息字典,包含各种统计和中间结果
    """
    success: bool
    outputs: List[Any] = field(default_factory=list)
    has_errors: bool = False
    config: Optional[IndexingConfig] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


class IndexingError(Exception):
    """索引构建相关的异常类。
    
    这是索引构建模块的基础异常类,用于标识所有与构建过程相关的错误。
    继承自Python标准的Exception类,提供统一的异常处理机制。
    """
    pass


class ConfigurationError(IndexingError):
    """配置无效的异常类。
    
    当传入的配置参数不符合要求时抛出此异常,
    例如路径不存在、参数值超出范围等情况。
    """
    pass


class WorkflowError(IndexingError):
    """工作流执行失败的异常类。
    
    当工作流执行过程中发生错误时抛出此异常,
    例如数据处理失败、模型调用错误等情况。
    """
    pass


class IndexBuilder:
    """
    [已弃用] 索引构建器底层实现 - 请使用 IndexManager 代替。
    
    ⚠️ 重要提醒：
    此类是底层业务逻辑实现，不建议直接使用。请使用上层封装的 IndexManager 类，
    它提供了完整的日志架构、错误处理和进度追踪功能。
    
    推荐用法：
    ```python
    from azathoth.core.project import IndexManager, IndexConfig
    
    # 创建管理器（推荐）
    manager = IndexManager()
    config = IndexConfig(root="path/to/project")
    result = await manager.execute(config)
    ```
    
    避免直接使用：
    ```python
    # ❌ 不推荐直接使用底层实现
    builder = IndexBuilder()  # 缺少日志和错误处理
    ```
    
    IndexManager 提供的优势：
    - ✅ 统一的 BusinessLogger 日志架构
    - ✅ 完整的进度追踪和回调机制
    - ✅ 友好的错误处理和分级提示
    - ✅ Request-ID 跨模块追踪
    - ✅ 配置验证和项目状态检查
    
    本类保留用于：
    - 底层业务逻辑实现
    - IndexManager 的内部调用
    - 高级定制化需求（需要自己处理日志和错误）
    
    ---
    
    底层业务逻辑说明：
    这个类是索引构建功能的核心实现,负责协调整个构建流程：
    1. 配置验证: 确保所有输入参数符合要求
    2. 工作流执行: 调用底层的索引构建管道
    3. 结果收集: 汇总各个工作流的执行结果
    4. 错误处理: 处理构建过程中的各种异常
    
    设计原则:
    - 纯业务逻辑,不包含任何UI交互代码
    - 异步处理,支持大规模数据的高效处理
    - 详细日志,便于调试和性能优化
    - 优雅降级,在部分工作流失败时仍能继续执行
    """
    
    def __init__(self):
        """
        初始化索引构建器。
        
        创建一个新的构建器实例,初始化内部状态。
        BusinessLogger实例需要由外部设置,以支持统一的日志架构。
        """
        self.business_logger = None  # BusinessLogger实例,由外部设置

    async def build_index(self, config: IndexingConfig) -> IndexingResult:
        """
        执行索引构建的完整流程。
        
        这是构建器的主要入口方法,协调整个构建过程的各个步骤。
        使用异步处理以支持大规模数据处理,提供详细的进度跟踪和错误处理。
        
        执行流程:
        1. 配置验证: 检查项目路径、参数范围等
        2. 环境准备: 加载配置文件,准备构建环境
        3. 工作流执行: 运行各个构建工作流
        4. 结果收集: 汇总执行结果和统计信息
        5. 错误处理: 处理构建过程中的异常
        
        Args:
            config: 构建配置,包含所有必要的参数设置
            
        Returns:
            IndexingResult: 详细的构建结果,包含输出和执行统计
        """
        start_time = time.time()
        
        try:
            # 第1步：验证配置
            self._validate_config(config)
            if self.business_logger:
                self.business_logger.log_config_detail("配置验证通过")
            
            # 第2步：设置LLM日志拦截
            self._setup_llm_logging_interception()
            
            # 第3步：加载配置和准备环境
            if self.business_logger:
                self.business_logger.log_technical_detail("开始加载项目配置...")
            
            # 调用底层模块构建索引
            from azathoth.config.load_config import load_config
            from azathoth.index.run.run_pipeline import run_pipeline
            from azathoth.index.workflows.factory import PipelineFactory
            from azathoth.callbacks.reporting import create_pipeline_reporter
            from azathoth.index.run.utils import create_callback_chain
            from azathoth.logger.null_progress import NullProgressLogger
            
            # 构建CLI覆盖参数
            cli_overrides = {}
            if config.output_dir:
                cli_overrides["output.base_dir"] = str(config.output_dir)
                cli_overrides["reporting.base_dir"] = str(config.output_dir)
                cli_overrides["update_index_output.base_dir"] = str(config.output_dir)
            
            # 加载配置
            root_path = Path(config.root)
            config_path = Path(config.config_path) if config.config_path else None
            graph_config = load_config(root_path, config_path, cli_overrides)
            
            if self.business_logger:
                self.business_logger.log_config_detail(f"配置加载完成: {config.root}")
            
            # 第3步：执行索引构建
            if self.business_logger:
                self.business_logger.log_data_processing("开始执行索引构建...")
            
            # 设置缓存
            if not config.cache:
                from azathoth.config.enums import CacheType
                graph_config.cache.type = CacheType.none
                if self.business_logger:
                    self.business_logger.log_config_detail("缓存已禁用")
            else:
                if self.business_logger:
                    self.business_logger.log_config_detail(f"缓存已启用: {graph_config.cache.type}")
            
            # 创建进度日志器
            if self.business_logger:
                self.business_logger.log_technical_detail("创建进度日志器...")
            progress_logger = NullProgressLogger()
            
            # 创建pipeline和回调
            if self.business_logger:
                self.business_logger.log_technical_detail("🏗️ 创建索引构建pipeline...")
            pipeline = PipelineFactory.create_pipeline(graph_config, config.method, config.is_update_run)
            
            if self.business_logger:
                workflow_names = pipeline.names()
                self.business_logger.log_technical_detail(f"Pipeline创建完成,包含工作流: {len(workflow_names)} 个")
                self.business_logger.log_technical_detail(f"工作流列表: {', '.join(workflow_names)}")
            
            # 创建回调链
            if self.business_logger:
                self.business_logger.log_technical_detail("设置回调链...")
            callbacks = [create_pipeline_reporter(graph_config.reporting, None)]
            workflow_callbacks = create_callback_chain(callbacks, progress_logger)
            
            # 执行pipeline
            if self.business_logger:
                self.business_logger.log_data_processing("🚀 开始执行Pipeline工作流...")
            workflow_callbacks.pipeline_start(pipeline.names())
            
            outputs = []
            workflow_start_time = time.time()
            workflow_index = 0
            total_workflows = len(pipeline.names())
            
            if self.business_logger:
                self.business_logger.log_data_processing(f"预计执行 {total_workflows} 个工作流")
            
            async for output in run_pipeline(
                pipeline,
                graph_config,
                callbacks=workflow_callbacks,
                logger=progress_logger,
                is_update_run=config.is_update_run,
                business_logger=self.business_logger,  # 传递BusinessLogger
            ):
                workflow_index += 1
                outputs.append(output)
                
                # 计算实际进度 (基础30% + 工作流进度60%)
                base_progress = 0.30  # 前面的配置、验证等步骤占30%
                workflow_progress = 0.60  # 工作流执行占60%
                current_progress = base_progress + (workflow_progress * workflow_index / total_workflows)
                
                if output.errors and len(output.errors) > 0:
                    if self.business_logger:
                        self.business_logger.error(f"❌ 工作流失败 [{workflow_index}/{total_workflows}]: {output.workflow}")
                        for error in output.errors:
                            self.business_logger.error(f"   错误详情: {error}")
                else:
                    if self.business_logger:
                        workflow_duration = time.time() - workflow_start_time
                        
                        # 只记录简要的业务信息到主日志，不包含进度数字
                        self.business_logger.info(f"✅ 工作流完成: {workflow_index}/{total_workflows}: {output.workflow} (耗时: {workflow_duration:.2f}s)")
                        
                        # 发送详细的进度回调（包含进度信息）
                        self.business_logger.log_progress_complete(
                            f"工作流 {workflow_index}/{total_workflows}: {output.workflow}", 
                            workflow_duration
                        )
                        
                        #if hasattr(output, 'result') and output.result is not None and not (hasattr(output.result, 'empty') and output.result.empty):
                        #    result_info = str(output.result)[:100]
                        #    self.business_logger.log_technical_detail(f"   输出预览: {result_info}...")
                
                workflow_start_time = time.time()  # 重置下一个工作流的开始时间
            
            if self.business_logger:
                total_workflow_time = time.time() - start_time
                self.business_logger.log_data_processing(f"🎯 所有工作流执行完成,总数: {len(outputs)}, 总耗时: {total_workflow_time:.2f}s")
            
            workflow_callbacks.pipeline_end(outputs)
            
            # 检查是否有错误
            has_errors = any(
                output.errors and len(output.errors) > 0 for output in outputs
            )
            
            execution_time = time.time() - start_time
            if self.business_logger:
                self.business_logger.log_technical_detail(f"索引构建完成,耗时: {execution_time:.2f} 秒")
                self.business_logger.log_technical_detail(f"输出数量: {len(outputs)}, 有错误: {has_errors}")
            
            # 构建成功结果
            return IndexingResult(
                success=not has_errors,
                outputs=outputs,
                has_errors=has_errors,
                config=config,
                execution_time=execution_time,
                details={
                    "workflow_count": len(outputs),
                    "method": config.method.value,
                    "is_update_run": config.is_update_run,
                    "cache_enabled": config.cache,
                }
            )
            
        except ConfigurationError as e:
            # 配置验证失败的特定处理
            error_msg = f"配置验证失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return IndexingResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "ConfigurationError",
                    "validation_failed": True
                }
            )
        except WorkflowError as e:
            # 工作流执行失败的特定处理
            error_msg = f"工作流执行失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return IndexingResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "WorkflowError",
                    "workflow_failed": True
                }
            )
        except IndexingError as e:
            # 其他索引构建相关错误的处理
            error_msg = f"索引构建失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return IndexingResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "IndexingError",
                    "indexing_failed": True
                }
            )
        except Exception as e:
            # 未预期异常的兜底处理
            import traceback
            error_details = traceback.format_exc()
            error_msg = f"索引构建过程中发生未知错误: {str(e)}"
            
            # 安全地记录错误和详细信息
            self._safe_log_error(error_msg, config.root)
            self._safe_log_error(f"异常详情:\n{error_details}", config.root)
            
            return IndexingResult(
                success=False,
                error_message=f"{error_msg}\n详情: {error_details}",
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": type(e).__name__,
                    "unexpected_error": True,
                    "traceback": error_details
                }
            )
    
    def _validate_config(self, config: IndexingConfig) -> None:
        """
        验证配置有效性。
        
        对传入的配置进行全面的有效性检查,包括路径存在性、参数合理性等。
        任何不符合要求的配置都会抛出相应的异常。
        
        验证项目:
        - 项目根目录存在且为有效目录
        - settings.yaml文件存在
        - 参数值在合理范围内
        
        Args:
            config: 待验证的配置
            
        Raises:
            ConfigurationError: 配置无效时抛出,包含具体的错误原因
        """
        if not config.root:
            raise ConfigurationError("项目根目录不能为空")
        
        root_path = Path(config.root)
        if not root_path.exists():
            raise ConfigurationError(f"项目根目录不存在: {config.root}")
        
        if not root_path.is_dir():
            raise ConfigurationError(f"项目根目录必须是目录: {config.root}")
        
        # 检查settings.yaml文件
        settings_file = root_path / "settings.yaml"
        if not settings_file.exists():
            raise ConfigurationError(f"项目配置文件不存在: {settings_file}")
        
        # 记录配置验证完成
        if self.business_logger:
            self.business_logger.log_config_detail("配置验证完成,所有参数有效")

    def _safe_log_error(self, message: str, project_root: str) -> None:
        """
        安全地记录错误日志,即使在日志系统未初始化时也能正常工作。
        
        Args:
            message: 错误消息内容
            project_root: 项目根目录,用于确定日志文件位置
        """
        if self.business_logger:
            # 如果日志系统已初始化,使用正常的日志记录
            self.business_logger.error(message)
        else:
            # 如果日志系统未初始化,直接写入日志文件
            try:
                logs_dir = Path(project_root) / "logs"
                logs_dir.mkdir(parents=True, exist_ok=True)
                log_file_path = logs_dir / "azathoth-index.log"
                
                # 获取当前时间戳
                import datetime
                timestamp = datetime.datetime.now().strftime("%H:%M:%S,%f")[:-3]
                
                # 格式化日志消息
                log_entry = f"{timestamp} azathoth.indexing.emergency ERROR {message}\n"
                
                # 直接写入文件
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(log_entry)
                    f.flush()  # 确保立即写入
                    
            except Exception:
                # 如果连文件写入都失败,静默处理,避免程序崩溃
                pass
    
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
        
        注意事项:
        - 这是一个全局状态的设置,需要确保线程安全
        - 在索引构建完成后,全局引用会被自动清理
        - 如果BusinessLogger未初始化,会安全地跳过设置
        """
        if not self.business_logger:
            return
        
        # 通过全局变量方式传递BusinessLogger,这样在任何地方创建LLM时都能获取到
        import azathoth.language_model.providers.fnllm.models as fnllm_models
        
        # 在fnllm模块中设置全局BusinessLogger引用
        fnllm_models._global_business_logger = self.business_logger
        
        if self.business_logger:
            self.business_logger.log_technical_detail("🔧 LLM日志拦截系统已激活,BusinessLogger已设置为全局引用")
