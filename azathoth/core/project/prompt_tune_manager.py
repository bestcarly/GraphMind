"""
Copyright (c) 2025 yanguangshun. All rights reserved.

提示词调优管理器,使用统一的日志架构和错误处理机制。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Callable

from azathoth.core.logging import BusinessLogger, ErrorInfo
from .prompt_tuning import PromptTuner, PromptTuningConfig, PromptTuningResult, PromptTuningError


@dataclass
class PromptTuneConfig:
    """
    提示词调优配置数据类。
    
    这个配置类是Manager层的输入参数封装,简化了外部调用的复杂度。
    与底层PromptTuningConfig相比,使用更直观的字符串类型和默认值。
    
    Attributes:
        root: 项目根目录路径,必须是已初始化的Azathoth项目
        config_path: 可选的自定义配置文件路径,默认使用settings.yaml
        domain: 可选的领域名称,如不指定则通过LLM自动检测
        language: 可选的语言设置,如不指定则通过文档内容自动检测
        selection_method: 文档选择方法字符串,支持"random"、"top"、"auto"
        limit: 参与调优的文档数量限制,影响处理时间和质量
        max_tokens: 生成提示词的最大token数,控制提示词长度
        chunk_size: 文档分块大小,影响文档理解的粒度
        overlap: 分块重叠大小,确保语义连续性
        discover_entity_types: 是否启用实体类型自动发现,增强提示词针对性
        output_path: 提示词输出目录,如不指定则使用项目默认prompts目录
        n_subset_max: 智能采样算法的最大子集数量
        k: 聚类采样的K值参数,影响文档多样性
        min_examples_required: 关系示例的最小数量要求,确保提示词质量
        progress_callback: 可选的进度回调函数,用于UI进度显示
        enable_llm_debug_logging: 是否启用LLM详细调试日志
                                 False(默认): 精简模式，只记录关键参数摘要、消息统计、响应统计，性能更好
                                 True: 详细模式，记录完整输入输出参数、完整消息内容、完整响应内容，便于调试
    """
    root: str                                      # 项目根目录
    config_path: Optional[str] = None              # 配置文件路径
    domain: Optional[str] = None                   # 领域名称
    language: Optional[str] = None                 # 语言设置
    selection_method: str = "random"               # 文档选择方法
    limit: int = 15                                # 文档数量限制
    max_tokens: int = 2000                         # 最大token数
    chunk_size: int = 1200                         # 分块大小
    overlap: int = 100                             # 重叠大小
    discover_entity_types: bool = True             # 是否发现实体类型
    output_path: Optional[str] = None              # 输出路径
    n_subset_max: int = 300                        # 最大子集数量
    k: int = 15                                    # K值参数
    min_examples_required: int = 2                 # 最小示例需求数
    progress_callback: Optional[Callable] = None  # 进度回调函数
    enable_llm_debug_logging: bool = False         # LLM详细调试日志开关（默认精简模式，性能更好）


@dataclass  
class PromptTuneResult:
    """
    提示词调优结果数据类。
    
    这是Manager层的统一返回格式,简化了结果处理。
    包含成功状态、执行统计和详细信息,便于UI层和API层使用。
    
    Attributes:
        success: 调优是否成功完成,用于快速判断执行状态
        error_message: 失败时的错误信息,CLI显示详细信息,API显示友好信息
        execution_time: 总执行时间（秒）,用于性能监控和用户体验
        request_id: 唯一的请求标识符,用于日志追踪和问题排查
        details: 详细信息字典,包含生成的提示词内容和执行统计
    """
    success: bool                      # 是否成功
    error_message: Optional[str] = ""  # 错误信息
    execution_time: float = 0.0        # 执行时间
    request_id: str = ""               # 请求ID
    details: Dict[str, Any] = field(default_factory=dict)


class PromptTuneManager:
    """
    提示词调优管理器,使用统一的日志架构。
    
    这个类是提示词调优功能的高级管理层,在核心业务逻辑之上提供：
    1. 统一的日志架构集成,支持进度跟踪和LLM调用分离
    2. 友好的错误处理机制,提供CLI和API双重适配
    3. 项目状态验证,确保调优环境的完整性
    4. 配置格式转换,简化外部接口的复杂度
    5. 进度回调包装,实现多层次的进度反馈
    
    职责范围:
    - 项目环境检查: 验证项目初始化状态和目录结构
    - 日志系统初始化: 建立BusinessLogger实例和LLM拦截
    - 配置参数转换: 将简化配置转换为核心层所需格式
    - 进度流程管理: 协调多步骤的调优流程和进度反馈
    - 错误分类处理: 提供针对性的错误信息和友好提示
    - 结果格式统一: 将核心结果包装为标准的Manager层格式
    
    设计模式:
    - 外观模式: 为复杂的调优流程提供简化的接口
    - 适配器模式: 在不同层次的配置和结果格式之间转换
    - 装饰器模式: 在核心业务逻辑上添加日志和错误处理
    """
    
    def __init__(self):
        """
        初始化提示词调优管理器。
        
        创建管理器实例,初始化内部组件。
        logger将在execute方法中根据项目路径动态创建,
        core_tuner是底层业务逻辑的执行器。
        """
        self.logger = None
        self.core_tuner = PromptTuner()
    
    async def execute(self, config: PromptTuneConfig) -> PromptTuneResult:
        """
        执行提示词调优的完整流程。
        
        这是调优管理器的主要入口方法,提供完整的端到端调优体验。
        整合了日志系统、进度跟踪、错误处理和结果包装,为上层提供统一的调用接口。
        
        执行阶段:
        1. 日志系统初始化: 创建BusinessLogger,设置Request-ID
        2. 项目环境检查: 验证项目结构和初始化状态
        3. 配置参数验证: 检查输入参数的有效性
        4. 日志目录准备: 确保日志文件的写入环境
        5. 配置格式转换: 将Manager配置转换为Core配置
        6. LLM日志拦截设置: 建立LLM调用的统一日志记录
        7. 核心调优执行: 调用底层调优器进行实际处理
        8. 结果包装返回: 将核心结果转换为Manager格式
        
        错误处理策略:
        - PromptTuningError: 调优过程的专门错误,提供针对性建议
        - 通用Exception: 未预期错误的兜底处理,记录详细信息
        - 错误分级: CLI返回详细技术信息,API返回用户友好信息
        
        Args:
            config: Manager层的调优配置,包含简化的参数设置
            
        Returns:
            PromptTuneResult: 统一格式的调优结果,包含执行状态和详细信息
        """
        start_time = time.time()
        
        try:
            # 初始化业务日志系统
            # 创建专门的BusinessLogger实例,支持进度跟踪和LLM拦截
            self.logger = BusinessLogger(
                "prompt-tune",
                config.root,
                config.progress_callback
            )
            
            # 设置LLM详细日志级别控制
            # 根据配置决定是否启用详细的LLM输入输出参数记录
            if hasattr(self.logger, 'set_llm_debug_mode'):
                self.logger.set_llm_debug_mode(config.enable_llm_debug_logging)
            
            request_id = self.logger.get_request_id()
            
            # 记录开始
            self.logger.info(f"开始执行提示词调优流程")
            self.logger.info(f"配置: root={config.root}, domain={config.domain}, language={config.language}")
            
            # 第1步：验证配置
            # 对Manager层配置进行基础验证,确保参数合理性
            self.logger.log_progress_start("正在验证配置")
            step_start = time.time()
            self._validate_config(config)
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("配置验证完成", step_duration)
            
            # 第2步：检查项目状态
            # 验证项目的初始化状态和目录结构完整性
            self.logger.log_progress_start("正在检查项目设置")
            step_start = time.time()
            project_path = Path(config.root)
            
            # 检查项目是否已初始化
            settings_file = project_path / "settings.yaml"
            if not settings_file.exists():
                raise ValueError(f"项目尚未初始化: {project_path}")
            
            # 检查input目录
            input_dir = project_path / "input"
            if not input_dir.exists() or not any(input_dir.iterdir()):
                raise ValueError(f"输入目录为空或不存在: {input_dir}")
            
            self.logger.info(f"项目状态检查通过: {project_path}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("项目设置检查完成", step_duration)
            
            # 第3步：创建日志目录
            # 确保日志文件的写入环境,为后续的详细日志记录做准备
            self.logger.log_progress_start("正在设置日志系统")
            step_start = time.time()
            logs_dir = project_path / "logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"日志目录准备完成: {logs_dir}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("日志系统设置完成", step_duration)
            
            # 第4步：转换配置格式
            # 将Manager层的简化配置转换为Core层所需的完整配置
            self.logger.log_progress_start("正在准备调优配置")
            step_start = time.time()
            
            # 转换为核心调优器需要的配置格式
            from azathoth.prompt_tune.types import DocSelectionType
            selection_method_map = {
                "random": DocSelectionType.RANDOM,
                "top": DocSelectionType.TOP,
                "auto": DocSelectionType.AUTO
            }
            
            core_config = PromptTuningConfig(
                root=config.root,
                config_path=config.config_path,
                domain=config.domain,
                language=config.language,
                selection_method=selection_method_map.get(config.selection_method, DocSelectionType.RANDOM),
                limit=config.limit,
                max_tokens=config.max_tokens,
                chunk_size=config.chunk_size,
                overlap=config.overlap,
                discover_entity_types=config.discover_entity_types,
                output_path=config.output_path,
                n_subset_max=config.n_subset_max,
                k=config.k,
                min_examples_required=config.min_examples_required
            )
            
            self.logger.info(f"配置转换完成: 文档选择方法={config.selection_method}, 限制={config.limit}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("调优配置准备完成", step_duration)
            
            # 第5步：执行核心调优逻辑 (包含多个子步骤)
            # 调用底层的PromptTuner进行实际的调优处理
            self.logger.log_progress_start("正在运行提示词调优")
            step_start = time.time()
            
            # 包装进度回调,将核心调优器的进度转发到我们的日志系统
            # 这样可以实现多层次的进度反馈：Core层 -> Manager层 -> UI层
            def wrapped_progress_callback(progress_info):
                # 如果有外部进度回调,也调用它
                if config.progress_callback:
                    config.progress_callback(progress_info)
                
                # 记录到我们的日志中
                if isinstance(progress_info, dict):
                    step_name = progress_info.get('step', 'Unknown step')
                    status = progress_info.get('status', 'running')
                    message = progress_info.get('message', '')
                    
                    if status == 'starting':
                        self.logger.log_progress_start(step_name)
                    elif status == 'completed':
                        duration = progress_info.get('duration')
                        self.logger.log_progress_complete(f"{step_name}完成", duration)
                    elif status == 'error':
                        error_msg = progress_info.get('error', message)
                        self.logger.log_progress_error(step_name, error_msg)
                    else:
                        self.logger.info(f"📊 {message}")
            
            # 在核心调优前设置LLM日志拦截
            self._setup_llm_logging_interception()
            
            # 设置PromptTuner的BusinessLogger
            # 让底层的业务逻辑也能使用统一的日志系统
            self.core_tuner.business_logger = self.logger
            
            # 调用核心调优器
            core_result = await self.core_tuner.tune_prompts(core_config)
            
            if not core_result.success:
                raise Exception(f"核心调优失败: {core_result.error_message}")
            
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("提示词调优完成", step_duration)
            
            # 记录调优结果
            # 提供详细的成功结果摘要,便于用户了解调优成果
            self.logger.info(f"🌟 提示词调优完成:")
            self.logger.info(f"  ✓ 领域: {core_result.domain}")
            self.logger.info(f"  ✓ 语言: {core_result.language}")
            self.logger.info(f"  ✓ 角色: {core_result.persona}")
            self.logger.info(f"  ✓ 图提取提示词: {len(core_result.extract_graph_prompt)} 字符")
            self.logger.info(f"  ✓ 实体摘要提示词: {len(core_result.entity_summarization_prompt)} 字符")
            self.logger.info(f"  ✓ 社区摘要提示词: {len(core_result.community_summarization_prompt)} 字符")
            
            execution_time = time.time() - start_time
            self.logger.info(f"🎉 提示词调优完成,总耗时: {execution_time:.2f} 秒")
            
            # 构建成功结果
            # 将核心层的结果包装为Manager层的统一格式
            return PromptTuneResult(
                success=True,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "project_path": str(project_path),
                    "domain": core_result.domain,
                    "language": core_result.language,
                    "persona": core_result.persona,
                    "extract_graph_prompt": core_result.extract_graph_prompt,
                    "entity_summarization_prompt": core_result.entity_summarization_prompt,
                    "community_summarization_prompt": core_result.community_summarization_prompt,
                    "prompt_lengths": {
                        "extract_graph": len(core_result.extract_graph_prompt),
                        "entity_summarization": len(core_result.entity_summarization_prompt),
                        "community_summarization": len(core_result.community_summarization_prompt)
                    },
                    "config": {
                        "selection_method": config.selection_method,
                        "limit": config.limit,
                        "max_tokens": config.max_tokens,
                        "discover_entity_types": config.discover_entity_types
                    },
                    "core_result": core_result.details
                }
            )
            
        except PromptTuningError as e:
            # 提示词调优的专门错误处理
            # 这类错误通常是业务逻辑层面的问题,需要针对性的建议
            execution_time = time.time() - start_time
            if self.logger:
                # 提示词调优的专门错误处理
                error_info = self.logger.log_business_error(
                    e, 
                    self._get_current_step(e),
                    "提示词调优过程中发生错误,请检查输入文档和配置参数"
                )
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"提示词调优失败: {str(e)}",
                    friendly_message="提示词调优过程中发生错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="prompt-tune",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return PromptTuneResult(
                success=False,
                error_message=error_info.detailed_message,  # CLI返回详细信息
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": "PromptTuningError",
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,  # API返回友好信息
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": config.root,
                    "suggestion": "请检查输入文档格式和数量,确保符合调优要求"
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
                    detailed_message=f"提示词调优执行失败: {str(e)}",
                    friendly_message="提示词调优过程中发生未知错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="prompt-tune",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return PromptTuneResult(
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
                    "project_path": config.root
                }
            )
    
    def _validate_config(self, config: PromptTuneConfig) -> None:
        """
        验证配置有效性。
        
        对Manager层的配置进行基础验证,主要检查参数的合理性和逻辑一致性。
        这里的验证相对宽松,主要是为了提前发现明显的配置错误。
        更详细的验证会在Core层的_validate_config中进行。
        
        验证项目:
        - 必需参数的存在性检查
        - 数值参数的范围验证
        - 参数间的逻辑关系检查
        - 路径的基本有效性验证
        
        Args:
            config: Manager层的调优配置
            
        Raises:
            ValueError: 配置参数无效时抛出,包含具体的错误描述
        """
        if not config.root:
            raise ValueError("项目根目录不能为空")
        
        # 验证路径存在
        project_path = Path(config.root)
        if not project_path.exists():
            raise ValueError(f"项目根目录不存在: {config.root}")
        
        # 验证数值参数
        if config.limit <= 0:
            raise ValueError(f"文档限制数必须大于0: {config.limit}")
        
        if config.max_tokens <= 0:
            raise ValueError(f"最大token数必须大于0: {config.max_tokens}")
        
        if config.chunk_size <= 0:
            raise ValueError(f"分块大小必须大于0: {config.chunk_size}")
        
        if config.overlap < 0 or config.overlap >= config.chunk_size:
            raise ValueError(f"重叠大小无效: {config.overlap} (应在0到{config.chunk_size}之间)")
    
    def _get_current_step(self, exception: Exception) -> str:
        """
        根据异常类型推断当前步骤。
        
        通过分析异常消息中的关键词,推断错误发生在调优流程的哪个步骤。
        这有助于提供更准确的错误处理和用户指导。
        
        推断逻辑:
        - 基于异常消息中的中英文关键词进行模式匹配
        - 按照调优流程的典型步骤进行分类
        - 提供默认的"Unknown step"作为兜底
        
        Args:
            exception: 捕获到的异常对象
            
        Returns:
            str: 推断的当前步骤名称,用于错误日志和用户提示
        """
        exception_msg = str(exception)
        
        if "文档" in exception_msg or "input" in exception_msg:
            return "Loading documents"
        elif "配置" in exception_msg or "config" in exception_msg:
            return "Validating configuration"
        elif "实体" in exception_msg or "entity" in exception_msg:
            return "Generating entity types"
        elif "领域" in exception_msg or "domain" in exception_msg:
            return "Detecting domain"
        elif "语言" in exception_msg or "language" in exception_msg:
            return "Detecting language"
        elif "角色" in exception_msg or "persona" in exception_msg:
            return "Generating persona"
        elif "提示词" in exception_msg or "prompt" in exception_msg:
            return "Generating prompts"
        else:
            return "Unknown step"
    
    def _setup_llm_logging_interception(self) -> None:
        """
        设置LLM日志拦截,通过全局变量方式传递BusinessLogger。
        
        为了实现LLM调用的统一日志管理,需要在LLM模型创建时注入BusinessLogger。
        由于LLM模型的创建发生在多个不同的模块中,使用全局变量的方式
        可以确保在任何地方创建LLM时都能获取到正确的BusinessLogger实例。
        
        实现机制:
        - 在fnllm模块中设置全局BusinessLogger引用
        - 所有通过ModelManager创建的LLM实例都会自动获取这个引用
        - 实现了LLM调用日志与主业务日志的统一管理
        
        注意事项:
        - 这是一个全局状态的设置,需要确保线程安全
        - 在调优完成后,全局引用会被自动清理
        - 如果BusinessLogger未初始化,会安全地跳过设置
        """
        if not self.logger:
            return
        
        # 通过全局变量方式传递BusinessLogger,这样在任何地方创建LLM时都能获取到
        import azathoth.language_model.providers.fnllm.models as fnllm_models
        
        # 在fnllm模块中设置全局BusinessLogger引用
        fnllm_models._global_business_logger = self.logger
        
        self.logger.info("🔧 LLM日志拦截系统已激活,BusinessLogger已设置为全局引用") 