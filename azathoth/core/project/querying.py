"""
Copyright (c) 2025 yanguangshun. All rights reserved.

[底层实现] 查询搜索的核心业务逻辑,不依赖任何UI层。

⚠️ 重要提醒 - 建议使用上层封装服务：

大多数情况下，请使用 QueryManager 而不是直接使用此模块中的类：

推荐用法（上层封装）：
```python
from azathoth.core.project import QueryManager, SearchConfig

# 创建管理器 - 包含完整的日志、错误处理、进度追踪
manager = QueryManager()
config = SearchConfig(root="path/to/project", query="your question", method="global")
result = await manager.execute(config)
```

避免直接使用（底层实现）：
```python
from azathoth.core.project import QueryEngine, QueryConfig

# ❌ 直接使用底层实现 - 缺少日志架构和错误处理
engine = QueryEngine()
config = QueryConfig(...)
result = await engine.search(config)
```

QueryManager 的优势：
- ✅ 统一的 BusinessLogger 日志架构
- ✅ Request-ID 追踪和进度回调
- ✅ 友好的错误处理和分级提示
- ✅ 项目状态验证和环境检查
- ✅ 标准化的结果格式

本模块保留用于：
- QueryManager 的内部实现
- 需要高度定制的特殊场景
- 框架开发和底层扩展

作者: yanguangshun AI助手: 柳诗言
最后修改时间: 2025-09-27
"""

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any, Union, List, AsyncGenerator


@dataclass
class QueryConfig:
    """
    [底层实现] 查询配置数据类 - 建议使用 SearchConfig 代替。
    
    ⚠️ 使用建议：
    对于一般用途，推荐使用更简化的 SearchConfig 类，它在 QueryManager 中使用。
    此类主要用于底层 QueryEngine 的内部实现。
    
    底层配置说明：
    这个配置类封装了查询搜索过程中需要的所有参数设置,
    包括查询方法、响应格式、社区设置等关键信息。
    
    Attributes:
        root: 项目根目录路径,必须包含settings.yaml文件和output目录
        query: 用户查询字符串
        method: 查询方法("global", "local", "drift", "basic")
        config_path: 可选的自定义配置文件路径,默认使用项目根目录下的settings.yaml
        data_dir: 可选的数据目录覆盖,默认使用output目录
        community_level: 社区层级(仅适用于某些查询方法)
        dynamic_community_selection: 是否启用动态社区选择
        response_type: 响应类型("Single Section" 或 "Multiple Paragraphs")
        streaming: 是否启用流式响应
    """
    root: str
    query: str
    method: str = "global"
    config_path: Optional[str] = None
    data_dir: Optional[str] = None
    community_level: Optional[int] = None
    dynamic_community_selection: bool = False
    response_type: str = "Single Section"
    streaming: bool = False


@dataclass
class QueryResult:
    """
    [底层实现] 查询结果数据类 - 建议使用 SearchResult 代替。
    
    ⚠️ 使用建议：
    对于上层应用，推荐使用 SearchResult 类，它提供了更简洁的接口。
    此类主要用于底层 QueryEngine 的详细结果返回。
    
    底层结果说明：
    封装了整个查询过程的执行结果,包括响应内容、上下文数据、
    执行统计以及详细的配置信息。
    
    Attributes:
        success: 查询是否成功完成
        response: 查询响应内容,可能是字符串、字典或生成器
        context_data: 上下文数据,包含用于生成响应的背景信息
        config: 使用的配置信息,用于结果追溯
        error_message: 失败时的错误信息,包含详细的错误描述
        execution_time: 总执行时间（秒）,用于性能分析
        details: 额外的详细信息字典,包含各种统计和中间结果
    """
    success: bool
    response: Union[str, Dict[str, Any], List[Dict[str, Any]], AsyncGenerator] = ""
    context_data: Union[str, List, Dict[str, Any]] = ""
    config: Optional[QueryConfig] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


class QueryError(Exception):
    """查询搜索相关的异常类。
    
    这是查询模块的基础异常类,用于标识所有与查询过程相关的错误。
    继承自Python标准的Exception类,提供统一的异常处理机制。
    """
    pass


class IndexDataError(QueryError):
    """索引数据不可用的异常类。
    
    当查询所需的索引数据文件缺失或损坏时抛出此异常,
    例如entities.parquet、communities.parquet等文件不存在。
    """
    pass


class SearchMethodError(QueryError):
    """查询方法无效的异常类。
    
    当指定的查询方法不存在或配置错误时抛出此异常,
    例如请求了不支持的查询方法或参数配置不正确。
    """
    pass


class ResponseGenerationError(QueryError):
    """响应生成失败的异常类。
    
    当查询引擎在生成响应时发生错误时抛出此异常,
    例如LLM调用失败、模板渲染错误等情况。
    """
    pass


class QueryEngine:
    """
    [已弃用] 查询引擎底层实现 - 请使用 QueryManager 代替。
    
    ⚠️ 重要提醒：
    此类是底层业务逻辑实现，不建议直接使用。请使用上层封装的 QueryManager 类，
    它提供了完整的日志架构、错误处理和进度追踪功能。
    
    推荐用法：
    ```python
    from azathoth.core.project import QueryManager, SearchConfig
    
    # 创建管理器（推荐）
    manager = QueryManager()
    config = SearchConfig(root="path/to/project", query="your question")
    result = await manager.execute(config)
    ```
    
    避免直接使用：
    ```python
    # ❌ 不推荐直接使用底层实现
    engine = QueryEngine()  # 缺少日志和错误处理
    ```
    
    QueryManager 提供的优势：
    - ✅ 统一的 BusinessLogger 日志架构
    - ✅ 完整的进度追踪和回调机制
    - ✅ 友好的错误处理和分级提示
    - ✅ Request-ID 跨模块追踪
    - ✅ 配置验证和项目状态检查
    
    本类保留用于：
    - 底层业务逻辑实现
    - QueryManager 的内部调用
    - 高级定制化需求（需要自己处理日志和错误）
    
    ---
    
    底层业务逻辑说明：
    这个类是查询功能的核心实现,负责协调整个查询流程：
    1. 配置验证: 确保所有输入参数符合要求
    2. 数据加载: 加载所需的索引数据文件
    3. 查询路由: 根据方法选择合适的查询引擎
    4. 结果生成: 执行查询并生成响应内容
    5. 错误处理: 处理查询过程中的各种异常
    
    设计原则:
    - 纯业务逻辑,不包含任何UI交互代码
    - 异步处理,支持流式响应和大规模数据处理
    - 详细日志,便于调试和性能优化
    - 模块化设计,支持多种查询方法的统一接口
    """
    
    def __init__(self):
        """
        初始化查询引擎。
        
        创建一个新的查询引擎实例,初始化内部状态。
        BusinessLogger实例需要由外部设置,以支持统一的日志架构。
        """
        self.business_logger = None  # BusinessLogger实例,由外部设置

    async def search(self, config: QueryConfig) -> QueryResult:
        """
        执行查询搜索的完整流程。
        
        这是查询引擎的主要入口方法,协调整个查询过程的各个步骤。
        使用异步处理以支持流式响应和大规模数据处理,提供详细的进度跟踪和错误处理。
        
        执行流程:
        1. 配置验证: 检查项目路径、查询参数等
        2. 数据加载: 加载所需的索引数据文件
        3. 查询路由: 根据方法选择合适的查询引擎
        4. 响应生成: 执行查询并生成响应内容
        5. 结果包装: 封装查询结果和统计信息
        
        Args:
            config: 查询配置,包含所有必要的参数设置
            
        Returns:
            QueryResult: 详细的查询结果,包含响应和执行统计
        """
        start_time = time.time()
        
        try:
            # 第1步：验证配置
            if self.business_logger:
                self.business_logger.log_config_detail("开始验证查询配置...")
            self._validate_config(config)
            if self.business_logger:
                self.business_logger.log_config_detail("查询配置验证通过")
            
            # 第2步：加载配置和准备环境
            if self.business_logger:
                self.business_logger.log_technical_detail("开始加载项目配置...")
            
            # 调用现有的API进行查询
            from azathoth.config.load_config import load_config
            
            # 构建CLI覆盖参数
            cli_overrides = {}
            if config.data_dir:
                cli_overrides["output.base_dir"] = str(config.data_dir)
            
            # 加载配置
            root_path = Path(config.root)
            config_path = Path(config.config_path) if config.config_path else None
            graph_config = load_config(root_path, config_path, cli_overrides)
            
            if self.business_logger:
                self.business_logger.log_config_detail(f"配置加载完成: {config.root}")
            
            # 第3步：执行查询搜索
            if self.business_logger:
                self.business_logger.log_data_processing(f"开始执行{config.method}查询...")
                self.business_logger.log_technical_detail(f"查询方法: {config.method}, 流式模式: {config.streaming}")
            
            # 根据查询方法路由到不同的处理函数
            if config.method == "global":
                if self.business_logger:
                    self.business_logger.log_technical_detail("选择全局查询引擎...")
                response, context_data = await self._execute_global_search(config, graph_config)
            elif config.method == "local":
                if self.business_logger:
                    self.business_logger.log_technical_detail("选择本地查询引擎...")
                response, context_data = await self._execute_local_search(config, graph_config)
            elif config.method == "drift":
                if self.business_logger:
                    self.business_logger.log_technical_detail("选择漂移查询引擎...")
                response, context_data = await self._execute_drift_search(config, graph_config)
            elif config.method == "basic":
                if self.business_logger:
                    self.business_logger.log_technical_detail("选择基础查询引擎...")
                response, context_data = await self._execute_basic_search(config, graph_config)
            else:
                raise SearchMethodError(f"不支持的查询方法: {config.method}")
            
            execution_time = time.time() - start_time
            if self.business_logger:
                self.business_logger.log_technical_detail(f"查询搜索完成,耗时: {execution_time:.2f} 秒")
                response_preview = str(response)[:200] if response else ""
                self.business_logger.log_technical_detail(f"响应预览: {response_preview}...")
            
            # 构建成功结果
            return QueryResult(
                success=True,
                response=response,
                context_data=context_data,
                config=config,
                execution_time=execution_time,
                details={
                    "method": config.method,
                    "query": config.query,
                    "streaming": config.streaming,
                    "response_type": config.response_type,
                    "community_level": config.community_level,
                    "dynamic_community_selection": config.dynamic_community_selection,
                }
            )
            
        except IndexDataError as e:
            # 索引数据问题的特定处理
            error_msg = f"索引数据不可用: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return QueryResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "IndexDataError",
                    "data_missing": True
                }
            )
        except SearchMethodError as e:
            # 查询方法问题的特定处理
            error_msg = f"查询方法错误: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return QueryResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "SearchMethodError",
                    "method_invalid": True
                }
            )
        except ResponseGenerationError as e:
            # 响应生成问题的特定处理
            error_msg = f"响应生成失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return QueryResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "ResponseGenerationError",
                    "generation_failed": True
                }
            )
        except QueryError as e:
            # 其他查询相关错误的处理
            error_msg = f"查询执行失败: {str(e)}"
            self._safe_log_error(error_msg, config.root)
            return QueryResult(
                success=False,
                error_message=error_msg,
                config=config,
                execution_time=time.time() - start_time,
                details={
                    "error_type": "QueryError",
                    "query_failed": True
                }
            )
        except Exception as e:
            # 未预期异常的兜底处理
            import traceback
            error_details = traceback.format_exc()
            error_msg = f"查询搜索过程中发生未知错误: {str(e)}"
            
            # 安全地记录错误和详细信息
            self._safe_log_error(error_msg, config.root)
            self._safe_log_error(f"异常详情:\n{error_details}", config.root)
            
            return QueryResult(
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
    
    async def _execute_global_search(self, config: QueryConfig, graph_config) -> tuple:
        """执行全局搜索。"""
        try:
            # 导入底层查询模块,不依赖api层
            from azathoth.query.factory import get_global_search_engine
            from azathoth.query.indexer_adapters import (
                read_indexer_communities,
                read_indexer_entities,
                read_indexer_reports,
            )
            from azathoth.utils.api import create_storage_from_config, load_search_prompt
            from azathoth.utils.storage import load_table_from_storage
            
            # 直接加载数据文件,不依赖CLI层
            if self.business_logger:
                self.business_logger.log_data_processing("创建存储对象...")
            storage_obj = create_storage_from_config(graph_config.output)
            
            # 加载必需的数据文件
            if self.business_logger:
                self.business_logger.log_file_operation("📁 开始加载全局查询索引数据文件...")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载实体数据: entities.parquet")
            entities = await load_table_from_storage(name="entities", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 实体数据加载完成: {len(entities)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载社区数据: communities.parquet")
            communities = await load_table_from_storage(name="communities", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 社区数据加载完成: {len(communities)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载社区报告: community_reports.parquet")
            community_reports = await load_table_from_storage(name="community_reports", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 社区报告加载完成: {len(community_reports)} 条记录")
            
            # 检查是否是多索引配置
            if graph_config.outputs:
                # 多索引搜索暂不支持
                raise SearchMethodError("多索引全局搜索暂不支持")
            
            # 数据预处理
            if self.business_logger:
                self.business_logger.log_data_processing("开始数据预处理...")
            communities_ = read_indexer_communities(communities, community_reports)
            reports = read_indexer_reports(
                community_reports,
                communities,
                community_level=config.community_level,
                dynamic_community_selection=config.dynamic_community_selection,
            )
            entities_ = read_indexer_entities(
                entities, communities, community_level=config.community_level
            )
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 数据预处理完成: {len(reports)} 个报告, {len(entities_)} 个实体")
            
            # 加载提示词
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载查询提示词模板...")
            map_prompt = load_search_prompt(graph_config.root_dir, graph_config.global_search.map_prompt)
            reduce_prompt = load_search_prompt(graph_config.root_dir, graph_config.global_search.reduce_prompt)
            knowledge_prompt = load_search_prompt(graph_config.root_dir, graph_config.global_search.knowledge_prompt)
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 提示词模板加载完成")
            
            # 创建搜索引擎
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建全局搜索引擎...")
            search_engine = get_global_search_engine(
                graph_config,
                reports=reports,
                entities=entities_,
                communities=communities_,
                response_type=config.response_type,
                dynamic_community_selection=config.dynamic_community_selection,
                map_system_prompt=map_prompt,
                reduce_system_prompt=reduce_prompt,
                general_knowledge_inclusion_prompt=knowledge_prompt,
                callbacks=None,
                business_logger=self.business_logger,
            )
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 全局搜索引擎创建完成")
            
            if config.streaming:
                # 返回流式生成器
                if self.business_logger:
                    self.business_logger.log_technical_detail("🚀 开始流式查询...")
                generator = search_engine.stream_search(query=config.query)
                return generator, {}
            else:
                # 收集完整响应
                if self.business_logger:
                    self.business_logger.log_technical_detail("🚀 开始完整查询...")
                full_response = ""
                context_data = {}
                
                async for chunk in search_engine.stream_search(query=config.query):
                    full_response += chunk
                
                if self.business_logger:
                    response_length = len(full_response)
                    self.business_logger.log_technical_detail(f"✓ 查询响应生成完成: {response_length} 字符")
                    
                return full_response, context_data
                
        except Exception as e:
            raise ResponseGenerationError(f"全局搜索失败: {str(e)}")
    
    async def _execute_local_search(self, config: QueryConfig, graph_config) -> tuple:
        """执行本地搜索。"""
        try:
            # 导入底层查询模块,不依赖api层
            from azathoth.query.factory import get_local_search_engine
            from azathoth.query.indexer_adapters import (
                read_indexer_communities,
                read_indexer_entities,
                read_indexer_relationships,
                read_indexer_reports,
                read_indexer_text_units,
                read_indexer_covariates,
            )
            from azathoth.utils.api import create_storage_from_config, load_search_prompt, get_embedding_store
            from azathoth.utils.storage import load_table_from_storage, storage_has_table
            from azathoth.config.embeddings import entity_description_embedding
            
            # 直接加载数据文件,不依赖CLI层
            if self.business_logger:
                self.business_logger.log_data_processing("创建存储对象...")
            storage_obj = create_storage_from_config(graph_config.output)
            
            # 加载必需的数据文件
            if self.business_logger:
                self.business_logger.log_file_operation("📁 开始加载本地查询索引数据文件...")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载实体数据: entities.parquet")
            entities = await load_table_from_storage(name="entities", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 实体数据加载完成: {len(entities)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载社区数据: communities.parquet")
            communities = await load_table_from_storage(name="communities", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 社区数据加载完成: {len(communities)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载社区报告: community_reports.parquet")
            community_reports = await load_table_from_storage(name="community_reports", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 社区报告加载完成: {len(community_reports)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载文本单元: text_units.parquet")
            text_units = await load_table_from_storage(name="text_units", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 文本单元加载完成: {len(text_units)} 条记录")
                
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载关系数据: relationships.parquet")
            relationships = await load_table_from_storage(name="relationships", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 关系数据加载完成: {len(relationships)} 条记录")
            
            # 检查可选的协变量数据
            covariates = None
            if self.business_logger:
                self.business_logger.log_file_operation("📁 检查协变量数据: covariates.parquet")
            has_covariates = await storage_has_table("covariates", storage_obj)
            if has_covariates:
                if self.business_logger:
                    self.business_logger.log_file_operation("📁 加载协变量数据: covariates.parquet")
                covariates = await load_table_from_storage(name="covariates", storage=storage_obj)
                if self.business_logger:
                    self.business_logger.log_data_processing(f"✓ 协变量数据加载完成: {len(covariates)} 条记录")
            else:
                if self.business_logger:
                    self.business_logger.log_data_processing("ℹ️ 协变量数据不存在，跳过加载")
            
            # 检查是否是多索引配置
            if graph_config.outputs:
                # 多索引搜索暂不支持
                raise SearchMethodError("多索引本地搜索暂不支持")
            
            # 数据预处理
            if self.business_logger:
                self.business_logger.log_data_processing("开始本地查询数据预处理...")
            communities_ = read_indexer_communities(communities, community_reports)
            entities_ = read_indexer_entities(
                entities, communities, community_level=config.community_level
            )
            relationships_ = read_indexer_relationships(relationships)
            reports_ = read_indexer_reports(
                community_reports,
                communities,
                community_level=config.community_level,
            )
            text_units_ = read_indexer_text_units(text_units)
            covariates_ = read_indexer_covariates(covariates) if covariates is not None else None
            if self.business_logger:
                covariate_count = len(covariates_) if covariates_ is not None else 0
                self.business_logger.log_data_processing(f"✓ 本地查询数据预处理完成: {len(entities_)} 个实体, {len(relationships_)} 个关系, {len(text_units_)} 个文本单元, {covariate_count} 个协变量")
            
            # 加载提示词
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载本地搜索提示词模板...")
            system_prompt = load_search_prompt(graph_config.root_dir, graph_config.local_search.prompt)
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 本地搜索提示词模板加载完成")
            
            # 创建嵌入存储
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建向量嵌入存储...")
            vector_store_args = {}
            for index, store in graph_config.vector_store.items():
                vector_store_args[index] = store.model_dump()
            
            description_embedding_store = get_embedding_store(
                config_args=vector_store_args,
                embedding_name=entity_description_embedding,
            )
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 向量嵌入存储创建完成")
            
            # 创建搜索引擎
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建本地搜索引擎...")
            search_engine = get_local_search_engine(
                graph_config,
                reports=reports_,
                text_units=text_units_,
                entities=entities_,
                relationships=relationships_,
                covariates={"claims": covariates_} if covariates_ else None,
                description_embedding_store=description_embedding_store,
                response_type=config.response_type,
                system_prompt=system_prompt,
                callbacks=None,
                business_logger=self.business_logger,
            )
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 本地搜索引擎创建完成")
            
            if config.streaming:
                # 返回流式生成器
                if self.business_logger:
                    self.business_logger.log_technical_detail("🚀 开始本地流式查询...")
                generator = search_engine.stream_search(query=config.query)
                return generator, {}
            else:
                # 收集完整响应
                if self.business_logger:
                    self.business_logger.log_technical_detail("🚀 开始本地完整查询...")
                full_response = ""
                context_data = {}
                
                async for chunk in search_engine.stream_search(query=config.query):
                    full_response += chunk
                
                if self.business_logger:
                    response_length = len(full_response)
                    self.business_logger.log_technical_detail(f"✓ 本地查询响应生成完成: {response_length} 字符")
                    
                return full_response, context_data
                
        except Exception as e:
            raise ResponseGenerationError(f"本地搜索失败: {str(e)}")
    
    async def _execute_drift_search(self, config: QueryConfig, graph_config) -> tuple:
        """执行漂移搜索。"""
        try:
            # 导入底层查询模块,不依赖api层
            from azathoth.query.factory import get_drift_search_engine
            from azathoth.query.indexer_adapters import (
                read_indexer_communities,
                read_indexer_entities,
                read_indexer_relationships,
                read_indexer_reports,
                read_indexer_text_units,
                read_indexer_report_embeddings,
            )
            from azathoth.utils.api import create_storage_from_config, load_search_prompt, get_embedding_store
            from azathoth.utils.storage import load_table_from_storage
            from azathoth.config.embeddings import entity_description_embedding, community_full_content_embedding
            
            # 直接加载数据文件,不依赖CLI层
            if self.business_logger:
                self.business_logger.log_data_processing("创建存储对象...")
            storage_obj = create_storage_from_config(graph_config.output)
            
            # 加载必需的数据文件  
            if self.business_logger:
                self.business_logger.log_file_operation("📁 开始加载漂移查询索引数据文件...")
                
            entities = await load_table_from_storage(name="entities", storage=storage_obj)
            communities = await load_table_from_storage(name="communities", storage=storage_obj)
            community_reports = await load_table_from_storage(name="community_reports", storage=storage_obj)
            text_units = await load_table_from_storage(name="text_units", storage=storage_obj)
            relationships = await load_table_from_storage(name="relationships", storage=storage_obj)
            
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 漂移查询数据加载完成: 实体{len(entities)}, 社区{len(communities)}, 文本单元{len(text_units)}, 关系{len(relationships)}")
            
            # 检查是否是多索引配置
            if graph_config.outputs:
                # 多索引搜索暂不支持
                raise SearchMethodError("多索引漂移搜索暂不支持")
            
            # 数据预处理
            if self.business_logger:
                self.business_logger.log_data_processing("开始漂移查询数据预处理...")
            communities_ = read_indexer_communities(communities, community_reports)
            entities_ = read_indexer_entities(
                entities, communities, community_level=config.community_level
            )
            relationships_ = read_indexer_relationships(relationships)
            reports_ = read_indexer_reports(
                community_reports,
                communities,
                community_level=config.community_level,
            )
            text_units_ = read_indexer_text_units(text_units)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 漂移查询数据预处理完成: {len(entities_)} 个实体, {len(reports_)} 个报告, {len(text_units_)} 个文本单元")
            
            # 加载提示词
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载漂移搜索提示词模板...")
            system_prompt = load_search_prompt(graph_config.root_dir, graph_config.drift_search.prompt)
            reduce_prompt = load_search_prompt(graph_config.root_dir, graph_config.drift_search.reduce_prompt)
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 漂移搜索提示词模板加载完成")
            
            # 创建嵌入存储
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建漂移查询向量嵌入存储...")
            vector_store_args = {}
            for index, store in graph_config.vector_store.items():
                vector_store_args[index] = store.model_dump()
            
            description_embedding_store = get_embedding_store(
                config_args=vector_store_args,
                embedding_name=entity_description_embedding,
            )
            
            full_content_embedding_store = get_embedding_store(
                config_args=vector_store_args,
                embedding_name=community_full_content_embedding,
            )
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 向量嵌入存储创建完成")
            
            # 为reports加载嵌入
            if self.business_logger:
                self.business_logger.log_data_processing("📊 加载报告嵌入向量...")
            read_indexer_report_embeddings(reports_, full_content_embedding_store)
            if self.business_logger:
                self.business_logger.log_data_processing("✓ 报告嵌入向量加载完成")
            
            # 创建搜索引擎
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建漂移搜索引擎...")
            search_engine = get_drift_search_engine(
                config=graph_config,
                reports=reports_,
                text_units=text_units_,
                entities=entities_,
                relationships=relationships_,
                description_embedding_store=description_embedding_store,
                response_type=config.response_type,
                local_system_prompt=system_prompt,
                reduce_system_prompt=reduce_prompt,
                callbacks=None,
                business_logger=self.business_logger,
            )
            
            if config.streaming:
                # 返回流式生成器
                generator = search_engine.stream_search(query=config.query)
                return generator, {}
            else:
                # 收集完整响应
                full_response = ""
                context_data = {}
                
                async for chunk in search_engine.stream_search(query=config.query):
                    full_response += chunk
                    
                return full_response, context_data
                
        except Exception as e:
            raise ResponseGenerationError(f"漂移搜索失败: {str(e)}")
    
    async def _execute_basic_search(self, config: QueryConfig, graph_config) -> tuple:
        """执行基础搜索。"""
        try:
            # 导入底层查询模块,不依赖api层
            from azathoth.query.factory import get_basic_search_engine
            from azathoth.query.indexer_adapters import read_indexer_text_units
            from azathoth.utils.api import create_storage_from_config, load_search_prompt, get_embedding_store
            from azathoth.utils.storage import load_table_from_storage
            from azathoth.config.embeddings import text_unit_text_embedding
            
            # 直接加载数据文件,不依赖CLI层
            if self.business_logger:
                self.business_logger.log_data_processing("创建存储对象...")
            storage_obj = create_storage_from_config(graph_config.output)
            
            # 加载必需的数据文件(基础搜索只需要text_units)
            if self.business_logger:
                self.business_logger.log_file_operation("📁 开始加载基础查询索引数据文件...")
                self.business_logger.log_file_operation("📁 加载文本单元: text_units.parquet")
            text_units = await load_table_from_storage(name="text_units", storage=storage_obj)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 基础查询数据加载完成: 文本单元{len(text_units)} 条记录")
            
            # 检查是否是多索引配置
            if graph_config.outputs:
                # 多索引搜索暂不支持
                raise SearchMethodError("多索引基础搜索暂不支持")
            
            # 数据预处理
            if self.business_logger:
                self.business_logger.log_data_processing("开始基础查询数据预处理...")
            text_units_ = read_indexer_text_units(text_units)
            if self.business_logger:
                self.business_logger.log_data_processing(f"✓ 基础查询数据预处理完成: {len(text_units_)} 个文本单元")
            
            # 加载提示词
            if self.business_logger:
                self.business_logger.log_file_operation("📁 加载基础搜索提示词模板...")
            system_prompt = load_search_prompt(graph_config.root_dir, graph_config.basic_search.prompt)
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 基础搜索提示词模板加载完成")
            
            # 创建嵌入存储
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建基础查询文本嵌入存储...")
            vector_store_args = {}
            for index, store in graph_config.vector_store.items():
                vector_store_args[index] = store.model_dump()
            
            text_unit_embeddings = get_embedding_store(
                config_args=vector_store_args,
                embedding_name=text_unit_text_embedding,
            )
            if self.business_logger:
                self.business_logger.log_technical_detail("✓ 文本嵌入存储创建完成")
            
            # 创建搜索引擎
            if self.business_logger:
                self.business_logger.log_technical_detail("🔧 创建基础搜索引擎...")
            search_engine = get_basic_search_engine(
                text_units=text_units_,
                text_unit_embeddings=text_unit_embeddings,
                config=graph_config,
                system_prompt=system_prompt,
                response_type=config.response_type,
                callbacks=None,
                business_logger=self.business_logger,
            )
            
            if config.streaming:
                # 返回流式生成器
                generator = search_engine.stream_search(query=config.query)
                return generator, {}
            else:
                # 收集完整响应
                full_response = ""
                context_data = {}
                
                async for chunk in search_engine.stream_search(query=config.query):
                    full_response += chunk
                    
                return full_response, context_data
                
        except Exception as e:
            raise ResponseGenerationError(f"基础搜索失败: {str(e)}")
    
    def _validate_config(self, config: QueryConfig) -> None:
        """
        验证配置有效性。
        
        对传入的配置进行全面的有效性检查,包括路径存在性、参数合理性等。
        任何不符合要求的配置都会抛出相应的异常。
        
        验证项目:
        - 项目根目录存在且为有效目录
        - settings.yaml文件存在
        - 查询字符串非空
        - 查询方法有效
        - 参数值在合理范围内
        
        Args:
            config: 待验证的配置
            
        Raises:
            IndexDataError: 索引数据不可用时抛出
            SearchMethodError: 查询方法无效时抛出
        """
        if not config.root:
            raise IndexDataError("项目根目录不能为空")
        
        root_path = Path(config.root)
        if not root_path.exists():
            raise IndexDataError(f"项目根目录不存在: {config.root}")
        
        if not root_path.is_dir():
            raise IndexDataError(f"项目根目录必须是目录: {config.root}")
        
        # 检查settings.yaml文件
        settings_file = root_path / "settings.yaml"
        if not settings_file.exists():
            raise IndexDataError(f"项目配置文件不存在: {settings_file}")
        
        # 检查查询字符串
        if not config.query or not config.query.strip():
            raise SearchMethodError("查询字符串不能为空")
        
        # 检查查询方法
        valid_methods = ["global", "local", "drift", "basic"]
        if config.method not in valid_methods:
            raise SearchMethodError(f"无效的查询方法: {config.method}, 支持的方法: {valid_methods}")
        
        # 记录配置验证完成
        if self.business_logger:
            self.business_logger.log_config_detail("查询配置验证完成,所有参数有效")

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
                log_file_path = logs_dir / "azathoth-query.log"
                
                # 获取当前时间戳
                import datetime
                timestamp = datetime.datetime.now().strftime("%H:%M:%S,%f")[:-3]
                
                # 格式化日志消息
                log_entry = f"{timestamp} azathoth.querying.emergency ERROR {message}\n"
                
                # 直接写入文件
                with open(log_file_path, 'a', encoding='utf-8') as f:
                    f.write(log_entry)
                    f.flush()  # 确保立即写入
                    
            except Exception:
                # 如果连文件写入都失败,静默处理,避免程序崩溃
                pass
