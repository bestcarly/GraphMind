"""
Copyright (c) 2025 yanguangshun. All rights reserved.

[底层实现] 提示词调优的核心业务逻辑,不依赖任何UI层。

⚠️ 重要提醒 - 建议使用上层封装服务：

大多数情况下，请使用 PromptTuneManager 而不是直接使用此模块中的类：

推荐用法（上层封装）：
```python
from azathoth.core.project import PromptTuneManager, PromptTuneConfig

# 创建管理器 - 包含完整的日志、错误处理、进度追踪
manager = PromptTuneManager()
config = PromptTuneConfig(root="path/to/project")
result = await manager.execute(config)
```

避免直接使用（底层实现）：
```python
from azathoth.core.project import PromptTuner, PromptTuningConfig

# ❌ 直接使用底层实现 - 缺少日志架构和错误处理
tuner = PromptTuner()
config = PromptTuningConfig(...)
result = await tuner.tune_prompts(config)
```

PromptTuneManager 的优势：
- ✅ 统一的 BusinessLogger 日志架构
- ✅ Request-ID 追踪和进度回调
- ✅ 友好的错误处理和分级提示
- ✅ 项目状态验证和环境检查
- ✅ LLM 调用的详细日志分离

本模块保留用于：
- PromptTuneManager 的内部实现
- 需要高度定制的特殊场景
- 框架开发和底层扩展

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any

from azathoth.prompt_tune.types import DocSelectionType


@dataclass
class PromptTuningConfig:
    """
    [底层实现] 提示词调优配置数据类 - 建议使用 PromptTuneConfig 代替。
    
    ⚠️ 使用建议：
    对于一般用途，推荐使用更简化的 PromptTuneConfig 类，它在 PromptTuneManager 中使用。
    此类主要用于底层 PromptTuner 的内部实现。
    
    推荐用法：
    ```python
    from azathoth.core.project import PromptTuneConfig  # 简化版配置
    config = PromptTuneConfig(root="path/to/project", limit=10)
    ```
    
    vs 底层用法：
    ```python
    from azathoth.core.project import PromptTuningConfig  # 底层详细配置
    from azathoth.prompt_tune.types import DocSelectionType
    config = PromptTuningConfig(root="path", selection_method=DocSelectionType.RANDOM)
    ```
    
    ---
    
    底层配置说明：
    这个配置类封装了提示词调优过程中需要的所有参数设置,
    包括文档处理、模型配置、输出设置等关键信息。
    
    Attributes:
        root: 项目根目录路径,必须包含input目录和settings.yaml文件
        config_path: 可选的自定义配置文件路径,默认使用项目根目录下的settings.yaml
        domain: 可选的领域名称,如不指定则自动检测
        language: 可选的语言设置,如不指定则自动检测
        selection_method: 文档选择方法,支持随机、顶部、自动选择
        limit: 文档数量限制,控制输入文档的最大数量
        max_tokens: 最大token数限制,用于控制生成的提示词长度
        chunk_size: 文档分块大小,影响文档处理的粒度
        overlap: 分块重叠大小,确保文档分块间的连续性
        discover_entity_types: 是否启用实体类型自动发现功能
        output_path: 输出路径,如不指定则使用项目根目录下的prompt-tune子目录
        n_subset_max: 最大子集数量,用于智能采样算法
        k: K值参数,控制采样算法的聚类数量
        min_examples_required: 最小示例需求数,确保生成质量的底线
    """
    root: str
    config_path: Optional[str] = None
    domain: Optional[str] = None
    language: Optional[str] = None
    selection_method: DocSelectionType = DocSelectionType.RANDOM
    limit: int = 15
    max_tokens: int = 2000
    chunk_size: int = 1200
    overlap: int = 100
    discover_entity_types: bool = True
    output_path: Optional[str] = None
    n_subset_max: int = 300
    k: int = 15
    min_examples_required: int = 2


@dataclass
class PromptTuningResult:
    """
    [底层实现] 提示词调优结果数据类 - 建议使用 PromptTuneResult 代替。
    
    ⚠️ 使用建议：
    对于上层应用，推荐使用 PromptTuneResult 类，它提供了更简洁的接口。
    此类主要用于底层 PromptTuner 的详细结果返回。
    
    推荐用法：
    ```python
    from azathoth.core.project import PromptTuneManager
    manager = PromptTuneManager()
    result = await manager.execute(config)  # 返回 PromptTuneResult
    ```
    
    ---
    
    底层结果说明：
    封装了整个调优过程的执行结果,包括成功状态、生成的提示词内容、
    检测到的领域和语言信息,以及详细的执行统计信息。
    
    Attributes:
        success: 调优是否成功完成
        extract_graph_prompt: 生成的图提取提示词,用于实体关系抽取
        entity_summarization_prompt: 生成的实体摘要提示词,用于实体描述汇总
        community_summarization_prompt: 生成的社区摘要提示词,用于社区报告生成
        domain: 自动检测到的领域信息,影响提示词的专业性
        language: 自动检测到的语言信息,影响提示词的语言风格
        persona: 生成的专家角色描述,为提示词提供专业视角
        config: 使用的配置信息,用于结果追溯
        error_message: 失败时的错误信息,包含详细的错误描述
        execution_time: 总执行时间（秒）,用于性能分析
        details: 额外的详细信息字典,包含各种统计和中间结果
    """
    success: bool
    extract_graph_prompt: str = ""
    entity_summarization_prompt: str = ""
    community_summarization_prompt: str = ""
    domain: str = ""
    language: str = ""
    persona: str = ""
    config: Optional[PromptTuningConfig] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


class PromptTuningError(Exception):
    """提示词调优相关的异常类。
    
    这是提示词调优模块的基础异常类,用于标识所有与调优过程相关的错误。
    继承自Python标准的Exception类,提供统一的异常处理机制。
    """
    pass


class InvalidConfigError(PromptTuningError):
    """配置无效的异常类。
    
    当传入的配置参数不符合要求时抛出此异常,
    例如路径不存在、参数值超出范围等情况。
    """
    pass


class DocumentLoadError(PromptTuningError):
    """文档加载失败的异常类。
    
    当无法正确加载或处理输入文档时抛出此异常,
    例如文档格式不支持、文件损坏、编码错误等情况。
    """
    pass


class PromptTuner:
    """
    [已弃用] 提示词调优器底层实现 - 请使用 PromptTuneManager 代替。
    
    ⚠️ 重要提醒：
    此类是底层业务逻辑实现，不建议直接使用。请使用上层封装的 PromptTuneManager 类，
    它提供了完整的日志架构、错误处理和进度追踪功能。
    
    推荐用法：
    ```python
    from azathoth.core.project import PromptTuneManager, PromptTuneConfig
    
    # 创建管理器（推荐）
    manager = PromptTuneManager()
    config = PromptTuneConfig(root="path/to/project")
    result = await manager.execute(config)
    ```
    
    避免直接使用：
    ```python
    # ❌ 不推荐直接使用底层实现
    tuner = PromptTuner()  # 缺少日志和错误处理
    ```
    
    PromptTuneManager 提供的优势：
    - ✅ 统一的 BusinessLogger 日志架构
    - ✅ 完整的进度追踪和回调机制
    - ✅ 友好的错误处理和分级提示
    - ✅ LLM 调用的详细日志分离
    - ✅ Request-ID 跨模块追踪
    - ✅ 配置验证和项目状态检查
    
    本类保留用于：
    - 底层业务逻辑实现
    - PromptTuneManager 的内部调用
    - 高级定制化需求（需要自己处理日志和错误）
    
    ---
    
    底层业务逻辑说明：
    这个类是提示词调优功能的核心实现,负责协调整个调优流程：
    1. 配置验证: 确保所有输入参数符合要求
    2. 文档加载: 从输入目录读取并处理文档
    3. 内容分析: 自动检测领域、语言等特征
    4. 智能生成: 基于文档内容生成针对性的提示词
    5. 结果输出: 将生成的提示词保存到指定位置
    
    设计原则:
    - 纯业务逻辑,不包含任何UI交互代码
    - 异步处理,支持大批量文档的高效处理
    - 详细日志,便于调试和性能优化
    - 优雅降级,在部分功能失败时仍能继续执行
    """
    
    def __init__(self):
        """
        初始化提示词调优器。
        
        创建一个新的调优器实例,初始化内部状态。
        BusinessLogger实例需要由外部设置,以支持统一的日志架构。
        """
        self.business_logger = None  # BusinessLogger实例,由外部设置

    async def tune_prompts(self, config: PromptTuningConfig) -> PromptTuningResult:
        """
        执行提示词调优的完整流程。
        
        这是调优器的主要入口方法,协调整个调优过程的各个步骤。
        使用异步处理以支持LLM调用和大文件处理,提供详细的进度跟踪和错误处理。
        
        执行流程:
        1. 配置验证: 检查项目路径、参数范围等
        2. 文档加载: 读取input目录中的文件并进行智能分块
        3. 内容分析: 使用LLM检测领域、语言、生成角色等
        4. 提示词生成: 基于分析结果生成三类核心提示词
        5. 文件输出: 将生成的提示词保存到prompts目录
        
        Args:
            config: 调优配置,包含所有必要的参数设置
            
        Returns:
            PromptTuningResult: 详细的调优结果,包含生成的提示词和执行统计
        """
        start_time = time.time()
        
        try:
            # 第1步：验证配置
            # 确保所有必需的参数都有效,项目目录结构正确
            self._validate_config(config)
            if self.business_logger:
                self.business_logger.log_config_detail("配置验证通过")
            
            # 第2步：加载和处理文档
            # 从input目录读取文档,进行智能分块和采样
            if self.business_logger:
                self.business_logger.log_data_processing("开始加载和处理文档...")
            doc_list = await self._load_and_process_documents(config)
            if self.business_logger:
                self.business_logger.log_data_processing(f"成功加载 {len(doc_list)} 个文档块")
            
            # 第3步：生成提示词
            # 使用LLM分析文档内容并生成针对性的提示词
            if self.business_logger:
                self.business_logger.log_technical_detail("开始生成提示词...")
            prompts_data = await self._generate_prompts(config, doc_list)
            
            # 第4步：写入文件（如果指定了输出路径）
            # 将生成的提示词保存到文件系统,便于后续使用
            output_path = config.output_path
            if not output_path:
                # 如果没有指定输出路径,默认使用项目根目录下的prompt-tune子目录
                output_path = str(Path(config.root) / "prompt-tune")
            
            await self._write_prompt_files(output_path, prompts_data, config.root)
            
            execution_time = time.time() - start_time
            if self.business_logger:
                self.business_logger.log_technical_detail(f"提示词调优完成,耗时: {execution_time:.2f} 秒")
            
            # 构建成功结果
            return PromptTuningResult(
                success=True,
                extract_graph_prompt=prompts_data.get("extract_graph_prompt", ""),
                entity_summarization_prompt=prompts_data.get("entity_summarization_prompt", ""),
                community_summarization_prompt=prompts_data.get("community_summarization_prompt", ""),
                domain=prompts_data.get("domain", ""),
                language=prompts_data.get("language", ""),
                persona=prompts_data.get("persona", ""),
                config=config,
                execution_time=execution_time,
                details={
                    "document_count": len(doc_list),
                    "output_path": output_path,
                    "files_written": True,
                    "generation_method": config.selection_method.value,
                }
            )
            
        except InvalidConfigError as e:
            # 配置验证失败的特定处理
            error_msg = f"配置验证失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return PromptTuningResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "InvalidConfigError",
                    "validation_failed": True
                }
            )
        except DocumentLoadError as e:
            # 文档加载失败的特定处理
            error_msg = f"文档加载失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return PromptTuningResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "DocumentLoadError",
                    "document_load_failed": True
                }
            )
        except PromptTuningError as e:
            # 其他调优相关错误的处理
            error_msg = f"提示词调优失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return PromptTuningResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "PromptTuningError",
                    "tuning_failed": True
                }
            )
        except Exception as e:
            # 未预期异常的兜底处理
            # 获取详细的异常信息,包含完整的调用栈
            import traceback
            error_details = traceback.format_exc()
            error_msg = f"提示词调优过程中发生未知错误: {str(e)}"
            
            # 安全地记录错误和详细信息
            self._safe_log_error(error_msg, config.root)
            self._safe_log_error(f"异常详情:\n{error_details}", config.root)
            
            return PromptTuningResult(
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
    
    def _validate_config(self, config: PromptTuningConfig) -> None:
        """
        验证配置有效性。
        
        对传入的配置进行全面的有效性检查,包括路径存在性、参数范围、
        目录结构完整性等。任何不符合要求的配置都会抛出相应的异常。
        
        验证项目:
        - 项目根目录存在且为有效目录
        - input目录存在且包含可处理的文件
        - 数值参数在合理范围内
        - 参数间的逻辑关系正确
        
        Args:
            config: 待验证的配置
            
        Raises:
            InvalidConfigError: 配置无效时抛出,包含具体的错误原因
        """
        if not config.root:
            raise InvalidConfigError("项目根目录不能为空")
        
        root_path = Path(config.root)
        if not root_path.exists():
            raise InvalidConfigError(f"项目根目录不存在: {config.root}")
        
        if not root_path.is_dir():
            raise InvalidConfigError(f"项目根目录必须是目录: {config.root}")
        
        # 检查输入目录
        input_dir = root_path / "input"
        if not input_dir.exists():
            raise InvalidConfigError(f"输入目录不存在: {input_dir}")
        
        # 检查是否有输入文件
        input_files = list(input_dir.glob("*.*"))
        if not input_files:
            raise InvalidConfigError(f"输入目录中没有找到任何文件: {input_dir}")
        
        # 验证数值参数
        if config.limit <= 0:
            raise InvalidConfigError(f"文档限制必须大于0: {config.limit}")
        
        if config.max_tokens <= 0:
            raise InvalidConfigError(f"最大token数必须大于0: {config.max_tokens}")
        
        if config.chunk_size <= 0:
            raise InvalidConfigError(f"分块大小必须大于0: {config.chunk_size}")
        
        if config.overlap < 0:
            raise InvalidConfigError(f"重叠大小不能为负数: {config.overlap}")
        
        if config.min_examples_required <= 0:
            raise InvalidConfigError(f"最小示例数必须大于0: {config.min_examples_required}")
        
        # 记录配置验证完成
        if self.business_logger:
            self.business_logger.log_config_detail("配置验证完成,所有参数有效")
    
    async def _load_and_process_documents(self, config: PromptTuningConfig) -> list[str]:
        """
        加载和处理文档。
        
        从input目录读取文档文件,进行智能分块处理和采样。
        支持多种文档格式,使用配置的分块参数进行优化处理。
        
        处理流程:
        1. 扫描input目录,识别支持的文件格式
        2. 加载项目配置,获取分块设置
        3. 使用智能分块算法处理文档
        4. 根据选择方法进行文档采样
        5. 返回处理后的文档块列表
        
        Args:
            config: 调优配置,包含分块和采样参数
            
        Returns:
            list[str]: 处理后的文档块列表,每个元素为一个文档片段
            
        Raises:
            DocumentLoadError: 文档加载或处理失败时抛出
        """
        try:
            # 导入需要的模块（延迟导入避免循环依赖）
            from azathoth.config.load_config import load_config
            from azathoth.prompt_tune.loader.input import load_docs_in_chunks
            from azathoth.logger.factory import LoggerFactory, LoggerType
            
            # 文档加载详细步骤 - 整合到BusinessLogger
            if self.business_logger:
                self.business_logger.log_file_operation(f"loading input from root_dir=input")
                self.business_logger.log_file_operation(f"using file storage for input")
            
            # 加载配置
            root_path = Path(config.root).resolve()
            config_path = Path(config.config_path).resolve() if config.config_path else None
            graph_config = load_config(root_path, config_path)
            
            # 搜索输入文件
            input_dir = root_path / "input"
            if self.business_logger:
                self.business_logger.log_file_operation(f"search {input_dir} for files matching .*\\.txt$")
            
            # 统计文件数量
            input_files = list(input_dir.glob("*.txt"))
            if self.business_logger:
                self.business_logger.log_file_operation(f"Found {len(input_files)} InputFileType.text files, loading {min(len(input_files), config.limit)}")
                self.business_logger.log_data_processing(f"Total number of unfiltered InputFileType.text rows: {len(input_files)}")
            
            # 覆盖配置中的分块设置
            if config.chunk_size != graph_config.chunks.size:
                graph_config.chunks.size = config.chunk_size
                if self.business_logger:
                    self.business_logger.log_config_detail(f"覆盖分块大小: {config.chunk_size}")
            
            if config.overlap != graph_config.chunks.overlap:
                graph_config.chunks.overlap = config.overlap
                if self.business_logger:
                    self.business_logger.log_config_detail(f"覆盖重叠大小: {config.overlap}")
            
            # 文档分块处理
            if self.business_logger:
                self.business_logger.log_data_processing("Chunking documents...")
            
            # 使用静默的进度记录器,不在控制台输出
            progress_logger = LoggerFactory().create_logger(LoggerType.NONE)
            
            doc_list = await load_docs_in_chunks(
                root=str(root_path),
                config=graph_config,
                limit=config.limit,
                select_method=config.selection_method,
                logger=progress_logger,
                chunk_size=config.chunk_size,
                overlap=config.overlap,
                n_subset_max=config.n_subset_max,
                k=config.k,
            )
            
            if not doc_list:
                raise DocumentLoadError("没有加载到任何文档")
            
            if self.business_logger:
                self.business_logger.log_data_processing(f"文档加载完成,共处理 {len(doc_list)} 个文档块")
            return doc_list
            
        except Exception as e:
            # 捕获所有异常并提供详细的错误信息
            import traceback
            error_details = traceback.format_exc()
            self._safe_log_error(f"文档加载异常详情: {error_details}", config.root)
            raise DocumentLoadError(f"文档加载过程中发生错误: {str(e)}\n详情: {error_details}")
    
    async def _generate_prompts(self, config: PromptTuningConfig, doc_list: list[str]) -> Dict[str, str]:
        """
        生成各种类型的提示词。
        
        这是调优过程的核心步骤,使用LLM分析文档内容并生成三类主要的提示词：
        1. 图提取提示词: 用于从文档中抽取实体和关系
        2. 实体摘要提示词: 用于生成实体的描述性摘要
        3. 社区摘要提示词: 用于生成社区/集群的报告
        
        生成流程:
        1. 初始化LLM模型和配置
        2. 领域检测: 自动识别文档所属的专业领域
        3. 语言检测: 识别文档的主要语言
        4. 角色生成: 创建对应领域的专家角色
        5. 实体类型发现: 可选的实体类型自动识别
        6. 关系示例生成: 创建实体关系的示例
        7. 提示词组装: 基于以上信息组装最终的提示词
        
        Args:
            config: 调优配置,包含模型设置和生成参数
            doc_list: 预处理后的文档列表,作为分析的数据源
            
        Returns:
            Dict[str, str]: 包含各种提示词和元数据的字典
            键名包括: extract_graph_prompt, entity_summarization_prompt, 
                   community_summarization_prompt, domain, language, persona
            
        Raises:
            PromptTuningError: 提示词生成过程中的任何错误
        """
        try:
            # 导入相关模块
            from azathoth.config.load_config import load_config
            from azathoth.language_model.manager import ModelManager
            from azathoth.callbacks.noop_workflow_callbacks import NoopWorkflowCallbacks
            from azathoth.prompt_tune.defaults import PROMPT_TUNING_MODEL_ID
            from azathoth.prompt_tune.generator.domain import generate_domain
            from azathoth.prompt_tune.generator.language import detect_language
            from azathoth.prompt_tune.generator.persona import generate_persona
            from azathoth.prompt_tune.generator.community_report_rating import generate_community_report_rating
            from azathoth.prompt_tune.generator.entity_types import generate_entity_types
            from azathoth.prompt_tune.generator.entity_types_info import generate_entity_definitions
            from azathoth.prompt_tune.generator.entity_relationship import generate_entity_relationship_examples
            from azathoth.prompt_tune.generator.extract_graph_prompt import create_extract_graph_prompt
            from azathoth.prompt_tune.generator.entity_summarization_prompt import create_entity_summarization_prompt
            from azathoth.prompt_tune.generator.community_reporter_role import generate_community_reporter_role
            from azathoth.prompt_tune.generator.community_report_summarization import create_community_summarization_prompt
            
            # 加载配置
            root_path = Path(config.root).resolve()
            config_path = Path(config.config_path).resolve() if config.config_path else None
            graph_config = load_config(root_path, config_path)
            
            # LLM配置和创建步骤
            if self.business_logger:
                self.business_logger.log_technical_detail("正在检索语言模型配置...")
            default_llm_settings = graph_config.get_language_model_config(PROMPT_TUNING_MODEL_ID)
            
            if self.business_logger:
                self.business_logger.log_technical_detail("正在创建语言模型...")
            
            # 获取business_logger用于LLM日志拦截
            business_logger = getattr(self, 'business_logger', None)
            
            llm = ModelManager().register_chat(
                name="prompt_tuning", 
                model_type=default_llm_settings.type,
                config=default_llm_settings,
                callbacks=NoopWorkflowCallbacks(),
                cache=None,
                business_logger=business_logger,  # 传递BusinessLogger实现LLM拦截
            )
            
            # 生成领域
            domain = config.domain
            if not domain:
                if self.business_logger:
                    self.business_logger.log_technical_detail("正在生成领域信息...")
                domain = await generate_domain(llm, doc_list)
                if self.business_logger:
                    self.business_logger.log_technical_detail(f"生成领域信息: {domain}")
            
            # 检测语言
            language = config.language
            if not language:
                if self.business_logger:
                    self.business_logger.log_technical_detail("正在检测语言...")
                language = await detect_language(llm, doc_list)
            
            # 生成角色
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成人物角色...")
            persona = await generate_persona(llm, domain)
            if self.business_logger:
                self.business_logger.log_technical_detail(f"生成角色: {persona}")
            
            # 生成社区报告排序描述
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成社区报告评级描述...")
            community_report_ranking = await generate_community_report_rating(
                llm, domain=domain, persona=persona, docs=doc_list
            )
            if self.business_logger:
                self.business_logger.log_technical_detail(f"生成社区报告评级描述: {community_report_ranking}")
            
            # 实体类型发现（可选）
            entity_types = None
            entity_definitions = None  # 初始化entity_definitions变量
            extract_graph_llm_settings = graph_config.get_language_model_config(
                graph_config.extract_graph.model_id
            )
            if config.discover_entity_types:
                if self.business_logger:
                    self.business_logger.log_technical_detail("正在生成实体类型...")
                try:
                    entity_types = await generate_entity_types(
                        llm,
                        domain=domain,
                        persona=persona,
                        docs=doc_list,
                        language=language,
                        json_mode=extract_graph_llm_settings.model_supports_json or False,
                    )
                    if self.business_logger:
                        self.business_logger.log_technical_detail(f"生成实体类型: {entity_types}")
                    
                    # 为生成的实体类型生成定义
                    entity_definitions = None
                    if entity_types:
                        if self.business_logger:
                            self.business_logger.log_technical_detail("正在为实体类型生成定义...")
                        try:
                            # 确保entity_types是列表格式
                            entity_types_list = entity_types if isinstance(entity_types, list) else [entity_types] if entity_types else []
                            entity_definitions = await generate_entity_definitions(
                                llm,
                                entity_types=entity_types_list,
                                task=f"通过对非结构化文本的信息抽取与线索挖掘,识别 {domain} 中的关键实体及其相互关系",
                                domain=domain,
                                persona=persona,
                                language=language
                            )
                            if self.business_logger:
                                self.business_logger.log_technical_detail(f"生成实体类型定义: {len(entity_definitions) if entity_definitions else 0} 个定义")
                        except Exception as def_error:
                            # 记录实体定义生成的错误，但不影响主流程
                            self._safe_log_error(f"实体类型定义生成失败: {str(def_error)}", config.root)
                            entity_definitions = None
                            if self.business_logger:
                                self.business_logger.log_technical_detail("实体类型定义生成失败,继续主流程")
                except Exception as entity_error:
                    # 记录实体类型生成的具体错误
                    import traceback
                    entity_error_details = traceback.format_exc()
                    self._safe_log_error(f"实体类型生成失败: {str(entity_error)}", config.root)
                    self._safe_log_error(f"实体类型生成错误详情:\n{entity_error_details}", config.root)
                    # 继续执行,但不使用实体类型
                    entity_types = None
                    if self.business_logger:
                        self.business_logger.log_technical_detail("实体类型生成失败,继续使用无类型模式")
            
            # 生成实体关系示例
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成实体关系示例...")
            examples = await generate_entity_relationship_examples(
                llm,
                persona=persona,
                entity_types=entity_types,
                docs=doc_list,
                language=language,
                json_mode=extract_graph_llm_settings.model_supports_json or False,
            )
            
            # 生成图提取提示词
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成实体提取提示词...")
            extract_graph_prompt = create_extract_graph_prompt(
                entity_types=entity_types,
                docs=doc_list,
                examples=examples,
                language=language,
                json_mode=extract_graph_llm_settings.model_supports_json or False,
                encoding_model=extract_graph_llm_settings.encoding_model,
                max_token_count=config.max_tokens,
                min_examples_required=config.min_examples_required,
                entity_definitions=entity_definitions,
            )
            
            # 生成实体摘要提示词
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成实体汇总提示词...")
            entity_summarization_prompt = create_entity_summarization_prompt(
                persona=persona,
                language=language,
            )
            
            # 生成社区记者角色
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成社区报告角色...")
            community_reporter_role = await generate_community_reporter_role(
                llm, domain=domain, persona=persona, docs=doc_list
            )
            
            # 生成社区摘要提示词
            if self.business_logger:
                self.business_logger.log_technical_detail("正在生成社区汇总提示词...")
            community_summarization_prompt = create_community_summarization_prompt(
                persona=persona,
                role=community_reporter_role,
                report_rating_description=community_report_ranking,
                language=language,
            )
            
            if self.business_logger:
                self.business_logger.log_technical_detail("提示词生成完成")
            
            return {
                "extract_graph_prompt": extract_graph_prompt,
                "entity_summarization_prompt": entity_summarization_prompt,
                "community_summarization_prompt": community_summarization_prompt,
                "domain": domain,
                "language": language,
                "persona": persona,
            }
            
        except Exception as e:
            # 提供详细的错误信息和调用栈
            import traceback
            error_details = traceback.format_exc()
            self._safe_log_error(f"提示词生成失败: {str(e)}", config.root)
            self._safe_log_error(f"提示词生成错误详情:\n{error_details}", config.root)
            raise PromptTuningError(f"提示词生成过程中发生错误: {str(e)}\n详情: {error_details}")
    
    async def _write_prompt_files(self, output_path: str, prompts_data: Dict[str, str], project_root: str) -> None:
        """
        将生成的提示词写入文件。
        
        负责将调优生成的提示词内容保存到文件系统中,便于后续的索引构建使用。
        会自动创建必要的目录结构,并清理旧文件以避免冲突。
        
        写入流程:
        1. 清理输出目录中的旧文件
        2. 创建必要的目录结构
        3. 按照标准命名约定写入提示词文件
        4. 生成元数据文件记录调优信息
        5. 记录详细的文件操作日志
        
        文件映射:
        - extract_graph_prompt -> extract_graph.txt
        - entity_summarization_prompt -> summarize_descriptions.txt  
        - community_summarization_prompt -> community_report.txt
        - 元数据信息 -> metadata.txt
        
        Args:
            output_path: 输出目录路径,通常为项目根目录下的prompt-tune子目录
            prompts_data: 包含提示词数据的字典,由_generate_prompts方法生成
            project_root: 项目根目录,用于安全日志记录
            
        Raises:
            PromptTuningError: 文件写入过程中发生错误时抛出
        """
        try:
            output_dir = Path(output_path)
            
            # 先清理目录：如果目录存在,删除其中的所有文件
            if output_dir.exists():
                if self.business_logger:
                    self.business_logger.log_file_operation(f"清理目录中的原有文件: {output_dir}")
                
                # 遍历目录中的所有文件并删除
                for file_path in output_dir.glob("*"):
                    if file_path.is_file():
                        try:
                            file_path.unlink()
                            if self.business_logger:
                                self.business_logger.log_file_operation(f"删除原有文件: {file_path}")
                        except Exception as delete_error:
                            # 记录删除失败但继续执行
                            if self.business_logger:
                                self.business_logger.log_file_operation(f"删除文件失败但继续: {file_path}, 错误: {delete_error}")
                            else:
                                self._safe_log_error(f"删除文件失败: {file_path}, 错误: {delete_error}", project_root)
            
            # 确保目录存在
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 文件写入详细日志
            if self.business_logger:
                self.business_logger.log_file_operation(f"写入提示词目录: {output_dir}")
            
            # 定义文件映射 - 将内部的提示词键名映射到标准的文件名
            file_mappings = {
                "extract_graph_prompt": "extract_graph.txt",
                "entity_summarization_prompt": "summarize_descriptions.txt",
                "community_summarization_prompt": "community_report.txt",
            }
            
            # 写入文件
            for prompt_key, filename in file_mappings.items():
                if prompt_key in prompts_data:
                    file_path = output_dir / filename
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(prompts_data[prompt_key])
                    if self.business_logger:
                        self.business_logger.log_file_operation(f"写入提示词文件: {file_path}")
            
            # 写入元数据文件
            # 记录调优过程中检测到的领域、语言和生成的角色信息
            metadata_file = output_dir / "metadata.txt"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                f.write(f"Domain: {prompts_data.get('domain', '')}\n")
                f.write(f"Language: {prompts_data.get('language', '')}\n")
                f.write(f"Persona: {prompts_data.get('persona', '')}\n")
            if self.business_logger:
                self.business_logger.log_file_operation(f"写入元数据文件: {metadata_file}")
                self.business_logger.log_file_operation(f"提示词目录写入完成: {output_dir}")
            
        except Exception as e:
            # 提供详细的文件操作错误信息
            import traceback
            error_details = traceback.format_exc()
            self._safe_log_error(f"写入提示词文件失败: {str(e)}", project_root)
            self._safe_log_error(f"文件写入错误详情:\n{error_details}", project_root)
            raise PromptTuningError(f"写入提示词文件时发生错误: {str(e)}\n详情: {error_details}")

    def _safe_log_error(self, message: str, project_root: str) -> None:
        """
        安全地记录错误日志,即使在日志系统未初始化时也能正常工作。
        
        这是一个兜底的日志记录方法,确保即使在BusinessLogger未正确初始化的情况下,
        重要的错误信息也能被记录下来。采用多级降级策略：
        1. 优先使用BusinessLogger的标准日志记录
        2. 如果不可用,直接写入项目日志文件
        3. 如果项目日志文件也无法写入,使用临时文件
        4. 最后的兜底是静默处理,避免程序崩溃
        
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
                log_file_path = logs_dir / "azathoth-prompt-tune.log"
                
                # 获取当前时间戳
                import datetime
                timestamp = datetime.datetime.now().strftime("%H:%M:%S,%f")[:-3]
                
                # 格式化日志消息
                log_entry = f"{timestamp} azathoth.prompt_tuning.emergency ERROR {message}\n"
                
                # 直接写入文件
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(log_entry)
                    f.flush()  # 确保立即写入
                    
            except Exception as fallback_error:
                # 如果连文件写入都失败,记录到临时位置但不输出到控制台
                import tempfile
                try:
                    with tempfile.NamedTemporaryFile(mode='w', prefix='azathoth_error_', suffix='.log', delete=False, encoding='utf-8') as f:
                        f.write(f"日志记录失败,错误消息: {message}\n")
                        f.write(f"日志写入失败原因: {fallback_error}\n")
                except:
                    # 最后的兜底,什么都不做,避免控制台输出
                    pass 