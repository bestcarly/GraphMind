"""
Copyright (c) 2025 yanguangshun. All rights reserved.

查询管理器,使用统一的日志架构和错误处理机制。

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Callable, Union, List, AsyncGenerator

from azathoth.core.logging import BusinessLogger, ErrorInfo
from .querying import QueryEngine, QueryConfig, QueryResult, QueryError


@dataclass
class SearchConfig:
    """
    查询搜索配置数据类。
    
    这个配置类是Manager层的输入参数封装,简化了外部调用的复杂度。
    专注于用户最关心的核心参数,隐藏了内部实现的复杂性。
    
    Attributes:
        root: 项目根目录路径,必须是已初始化并完成索引构建的Azathoth项目
        config_path: 可选的自定义配置文件路径,默认使用settings.yaml
        data_dir: 可选的数据目录覆盖,默认使用output目录
        query: 用户查询字符串
        method: 查询方法("global", "local", "drift", "basic")
        community_level: 社区层级(仅适用于某些查询方法)
        dynamic_community_selection: 是否启用动态社区选择
        response_type: 响应类型("Single Section" 或 "Multiple Paragraphs")
        streaming: 是否启用流式响应
        progress_callback: 可选的进度回调函数,用于UI进度显示
    """
    root: str                                      # 项目根目录
    query: str                                     # 查询字符串
    method: str = "global"                         # 查询方法
    config_path: Optional[str] = None              # 配置文件路径
    data_dir: Optional[str] = None                 # 数据目录覆盖
    community_level: Optional[int] = None          # 社区层级
    dynamic_community_selection: bool = False     # 动态社区选择
    response_type: str = "Single Section"          # 响应类型
    streaming: bool = False                        # 是否流式响应
    progress_callback: Optional[Callable] = None  # 进度回调函数


@dataclass  
class SearchResult:
    """
    查询搜索结果数据类。
    
    这是Manager层的统一返回格式,简化了结果处理。
    包含成功状态、执行统计和详细信息,便于UI层和API层使用。
    
    Attributes:
        success: 查询是否成功完成,用于快速判断操作结果
        response: 查询响应内容,可能是字符串或字典
        context_data: 上下文数据,包含用于生成响应的背景信息
        error_message: 失败时的错误信息,CLI显示详细信息,API显示友好信息
        execution_time: 总执行时间（秒）,用于性能监控和用户体验
        request_id: 唯一的请求标识符,用于日志追踪和问题排查
        details: 详细信息字典,包含查询统计和配置信息
    """
    success: bool                      # 是否成功
    response: Union[str, Dict[str, Any], List[Dict[str, Any]], AsyncGenerator] = ""  # 查询响应
    context_data: Union[str, List, Dict[str, Any]] = ""  # 上下文数据
    error_message: Optional[str] = ""  # 错误信息
    execution_time: float = 0.0        # 执行时间
    request_id: str = ""               # 请求ID
    details: Dict[str, Any] = field(default_factory=dict)


class QueryManager:
    """
    查询管理器,使用统一的日志架构。
    
    这个类是查询功能的高级管理层,在核心业务逻辑之上提供：
    1. 统一的日志架构集成,支持详细的进度跟踪和操作记录
    2. 友好的错误处理机制,提供CLI和API双重适配的错误信息
    3. 项目状态验证,确保查询环境的准备就绪
    4. 多种查询方法的统一接口,简化调用复杂度
    5. 进度回调包装,实现多层次的状态反馈
    
    职责范围:
    - 环境准备检查: 验证项目状态和索引文件完整性
    - 日志系统初始化: 建立BusinessLogger实例和Request-ID
    - 查询方法路由: 根据配置选择合适的查询引擎
    - 数据加载协调: 加载所需的索引数据文件
    - 结果格式统一: 将核心结果包装为标准的Manager层格式
    - 错误分类处理: 提供针对性的错误信息和用户友好提示
    """
    
    def __init__(self):
        """
        初始化查询管理器。
        
        创建管理器实例,初始化内部组件。
        logger将在execute方法中根据项目路径动态创建,
        core_engine是底层业务逻辑的执行器。
        """
        self.logger = None
        self.core_engine = QueryEngine()
    
    async def execute(self, config: SearchConfig) -> SearchResult:
        """
        执行查询搜索的完整流程。
        
        这是查询管理器的主要入口方法,提供完整的端到端查询体验。
        整合了日志系统、进度跟踪、错误处理和结果包装,为上层提供统一的调用接口。
        
        执行阶段:
        1. 日志系统初始化: 创建BusinessLogger,设置Request-ID
        2. 配置参数验证: 检查输入参数的有效性和合理性
        3. 项目状态检查: 验证项目索引状态和数据文件完整性
        4. 日志目录准备: 确保日志文件的写入环境
        5. 查询方法路由: 根据配置选择合适的查询引擎
        6. 核心查询执行: 调用底层查询引擎进行实际处理
        7. 结果包装返回: 将核心结果转换为Manager格式
        
        Args:
            config: Manager层的查询配置,包含简化的参数设置
            
        Returns:
            SearchResult: 统一格式的查询结果,包含响应内容和执行统计
        """
        start_time = time.time()
        
        try:
            # 初始化业务日志系统
            self.logger = BusinessLogger(
                "query",
                config.root,
                config.progress_callback
            )
            request_id = self.logger.get_request_id()
            
            # 记录开始
            self.logger.info(f"开始执行查询搜索流程")
            self.logger.info(f"配置: root={config.root}, method={config.method}, query='{config.query[:50]}...'")
            
            # 第1步：验证配置
            self.logger.log_progress_start("正在验证配置")
            step_start = time.time()
            self._validate_config(config)
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("配置验证完成", step_duration)
            
            # 第2步：检查项目状态
            self.logger.log_progress_start("正在检查项目状态")
            step_start = time.time()
            project_path = Path(config.root)
            
            # 检查项目是否已初始化
            settings_file = project_path / "settings.yaml"
            if not settings_file.exists():
                raise ValueError(f"项目尚未初始化: {project_path}")
            
            # 检查输出目录是否存在
            output_dir = project_path / "output"
            if config.data_dir:
                output_dir = Path(config.data_dir)
            
            if not output_dir.exists():
                raise ValueError(f"索引输出目录不存在: {output_dir}")
                
            self.logger.info(f"项目状态检查通过: {project_path}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("项目状态检查完成", step_duration)
            
            # 第3步：创建日志目录
            self.logger.log_progress_start("正在设置日志系统")
            step_start = time.time()
            logs_dir = project_path / "logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"日志目录准备完成: {logs_dir}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("日志系统设置完成", step_duration)
            
            # 第4步：转换配置格式
            self.logger.log_progress_start("正在准备查询配置")
            step_start = time.time()
            
            # 转换为核心查询引擎需要的配置格式
            core_config = QueryConfig(
                root=config.root,
                config_path=config.config_path,
                data_dir=config.data_dir,
                query=config.query,
                method=config.method,
                community_level=config.community_level,
                dynamic_community_selection=config.dynamic_community_selection,
                response_type=config.response_type,
                streaming=config.streaming
            )
            
            self.logger.info(f"配置转换完成: 方法={config.method}, 流式={config.streaming}")
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("查询配置准备完成", step_duration)
            
            # 第5步：执行核心查询逻辑
            self.logger.log_progress_start("正在执行查询搜索")
            step_start = time.time()
            
            # 设置LLM日志拦截
            self._setup_llm_logging_interception()
            
            # 设置QueryEngine的BusinessLogger
            self.core_engine.business_logger = self.logger
            
            # 调用核心查询引擎
            core_result = await self.core_engine.search(core_config)
            
            if not core_result.success:
                raise Exception(f"核心查询执行失败: {core_result.error_message}")
            
            step_duration = time.time() - step_start
            self.logger.log_progress_complete("查询搜索完成", step_duration)
            
            # 记录查询结果
            if hasattr(core_result.response, '__aiter__'):
                # 流式响应，不显示预览
                response_preview = "[流式响应 - AsyncGenerator]"
            else:
                response_preview = str(core_result.response)[:200] if core_result.response else ""
            
            self.logger.info(f"🌟 查询搜索完成:")
            self.logger.info(f"  ✓ 查询方法: {config.method}")
            self.logger.info(f"  ✓ 响应预览: {response_preview}...")
            self.logger.info(f"  ✓ 流式模式: {config.streaming}")
            
            execution_time = time.time() - start_time
            self.logger.info(f"🎉 查询搜索完成,总耗时: {execution_time:.2f} 秒")
            
            # 构建成功结果
            return SearchResult(
                success=True,
                response=core_result.response,
                context_data=core_result.context_data,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "project_path": str(project_path),
                    "method": config.method,
                    "query": config.query,
                    "streaming": config.streaming,
                    "community_level": config.community_level,
                    "response_type": config.response_type,
                    "config": {
                        "method": config.method,
                        "dynamic_community_selection": config.dynamic_community_selection,
                        "streaming": config.streaming
                    },
                    "core_result": core_result.details
                }
            )
            
        except QueryError as e:
            # 查询的专门错误处理
            execution_time = time.time() - start_time
            if self.logger:
                error_info = self.logger.log_business_error(
                    e, 
                    self._get_current_step(e),
                    "查询执行过程中发生错误,请检查项目索引和查询参数"
                )
                request_id = self.logger.get_request_id()
            else:
                request_id = "unknown"
                error_info = ErrorInfo(
                    error_code="ERR_no_logger",
                    detailed_message=f"查询执行失败: {str(e)}",
                    friendly_message="查询执行过程中发生错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="query",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return SearchResult(
                success=False,
                error_message=error_info.detailed_message,
                execution_time=execution_time,
                request_id=request_id,
                details={
                    "error_type": "QueryError",
                    "error_code": error_info.error_code,
                    "friendly_message": error_info.friendly_message,
                    "exception_type": error_info.exception_type,
                    "timestamp": error_info.timestamp,
                    "project_path": config.root,
                    "suggestion": "请检查项目索引是否完整,查询参数是否正确"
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
                    detailed_message=f"查询执行失败: {str(e)}",
                    friendly_message="查询执行过程中发生未知错误,请联系管理员",
                    exception_type=type(e).__name__,
                    module_name="query",
                    timestamp=time.strftime('%Y-%m-%d %H:%M:%S')
                )
                
            return SearchResult(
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
    
    def _validate_config(self, config: SearchConfig) -> None:
        """
        验证配置有效性。
        
        对Manager层的配置进行基础验证,主要检查参数的合理性和逻辑一致性。
        
        Args:
            config: Manager层的查询配置
            
        Raises:
            ValueError: 配置参数无效时抛出,包含具体的错误描述
        """
        if not config.root:
            raise ValueError("项目根目录不能为空")
        
        if not config.query or not config.query.strip():
            raise ValueError("查询字符串不能为空")
        
        # 验证路径存在
        project_path = Path(config.root)
        if not project_path.exists():
            raise ValueError(f"项目根目录不存在: {config.root}")
        
        # 验证查询方法
        valid_methods = ["global", "local", "drift", "basic"]
        if config.method not in valid_methods:
            raise ValueError(f"无效的查询方法: {config.method}, 支持的方法: {valid_methods}")
        
        # 验证响应类型
        valid_response_types = ["Single Section", "Multiple Paragraphs"]
        if config.response_type not in valid_response_types:
            raise ValueError(f"无效的响应类型: {config.response_type}, 支持的类型: {valid_response_types}")
        
        # 验证社区层级
        if config.community_level is not None and config.community_level < 0:
            raise ValueError(f"社区层级不能为负数: {config.community_level}")
    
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
        elif "索引" in exception_msg or "index" in exception_msg:
            return "Loading index data"
        elif "查询" in exception_msg or "query" in exception_msg:
            return "Executing query"
        elif "响应" in exception_msg or "response" in exception_msg:
            return "Generating response"
        else:
            return "Unknown step"
    
    def _setup_llm_logging_interception(self) -> None:
        """
        设置LLM日志拦截,通过全局变量方式传递BusinessLogger。
        
        为了实现查询过程中LLM调用的统一日志管理,需要在LLM模型创建时注入BusinessLogger。
        由于查询过程中的LLM模型创建发生在多个不同的查询引擎中,使用全局变量的方式
        可以确保在任何地方创建LLM时都能获取到正确的BusinessLogger实例。
        
        实现机制:
        - 在fnllm模块中设置全局BusinessLogger引用
        - 所有通过ModelManager创建的LLM实例都会自动获取这个引用
        - 实现了查询过程中LLM调用日志与主业务日志的统一管理
        
        注意事项:
        - 这是一个全局状态的设置,需要确保线程安全
        - 在查询完成后,全局引用会被自动清理
        - 如果BusinessLogger未初始化,会安全地跳过设置
        """
        if not self.logger:
            return
        
        # 通过全局变量方式传递BusinessLogger,这样在任何地方创建LLM时都能获取到
        import azathoth.language_model.providers.fnllm.models as fnllm_models
        
        # 在fnllm模块中设置全局BusinessLogger引用
        fnllm_models._global_business_logger = self.logger
        
        self.logger.info("🔧 LLM日志拦截系统已激活,BusinessLogger已设置为全局引用")
