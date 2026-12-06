"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块用于基于LLM的实体图抽取工作流,通过大语言模型从文本中智能提取实体和关系,构建高质量的知识图谱基础结构.

📝 实体消歧功能状态说明:
- 当前版本: 智能实体消歧功能已暂时注释 (Lines 160-180)
- 原因: 功能完善中,为避免影响主流程稳定性
- 计划: 待完善后重新接入,预期提供多维度实体相似度分析
- 位置: get_summarized_entities_relationships() 函数中
- 替代方案: 当前使用原始实体数据,不进行消歧处理

🔧 重新启用方法:
1. 取消注释实体消歧代码块
2. 根据需要调整 EntityResolutionConfig 参数
3. 确保 resolve_entities 函数正常工作

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-09-07
"""

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from azathoth.cache.pipeline_cache import PipelineCache
from azathoth.callbacks.workflow_callbacks import WorkflowCallbacks
from azathoth.config.enums import AsyncType
from azathoth.config.models.graph_rag_config import GraphRagConfig
from azathoth.index.operations.entity_resolution import (
    EntityResolutionConfig,
    resolve_entities,
)
from azathoth.index.operations.extract_graph.extract_graph import (
    extract_graph as extractor,
)
from azathoth.index.operations.summarize_descriptions import (
    summarize_descriptions,
)
from azathoth.index.typing.context import PipelineRunContext
from azathoth.index.typing.workflow import WorkflowFunctionOutput
from azathoth.utils.storage import load_table_from_storage, write_table_to_storage

# 添加logger
logger = logging.getLogger(__name__)


async def run_workflow(
    config: GraphRagConfig,
    context: PipelineRunContext,
) -> WorkflowFunctionOutput:
    """
    执行基于LLM的实体图抽取工作流.
    
    该函数使用大语言模型从文本单元中智能提取实体和关系,并进行描述摘要生成,
    构建高质量的知识图谱基础结构.相比NLP方法具有更高的准确性和语义理解能力.
    
    参数:
        config (GraphRagConfig): 图RAG配置对象,包含LLM图抽取配置.
        context (PipelineRunContext): 流水线运行上下文.
    
    返回:
        WorkflowFunctionOutput: 包含提取的实体和关系DataFrame的工作流输出.
    """
    # 加载文本单元数据
    text_units = await load_table_from_storage("text_units", context.storage)

    # 获取图抽取LLM配置和策略
    extract_graph_llm_settings = config.get_language_model_config(
        config.extract_graph.model_id
    )
    extraction_strategy = config.extract_graph.resolved_strategy(
        config.root_dir, extract_graph_llm_settings
    )

    # 获取描述摘要LLM配置和策略
    summarization_llm_settings = config.get_language_model_config(
        config.summarize_descriptions.model_id
    )
    summarization_strategy = config.summarize_descriptions.resolved_strategy(
        config.root_dir, summarization_llm_settings
    )

    # 构建实体消歧配置
    deduplication_config = None
    if config.extract_graph.enable_entity_deduplication:
        deduplication_config = {
            "enabled": True,
            "model_id": config.extract_graph.deduplication_model_id or config.extract_graph.model_id,
            "extract_graph_model_id": config.extract_graph.model_id,
            "language": config.extract_graph.deduplication_language,
            "output_dir": config.root_dir + "/output/entity_deduplication_output",
            "num_threads": config.extract_graph.deduplication_num_threads
        }
        
        # 添加调试日志
        if hasattr(context, 'business_logger') and context.business_logger:
            context.business_logger.log_technical_detail(f"实体消歧配置: enabled={deduplication_config['enabled']}, model_id={deduplication_config['model_id']}, language={deduplication_config['language']}, num_threads={deduplication_config['num_threads']}")
    else:
        # 添加调试日志
        if hasattr(context, 'business_logger') and context.business_logger:
            context.business_logger.log_technical_detail(f"实体消歧未启用: enable_entity_deduplication={config.extract_graph.enable_entity_deduplication}")

    # 执行图抽取,获取处理后的实体关系和原始数据
    entities, relationships, raw_entities, raw_relationships = await extract_graph(
        text_units=text_units,
        callbacks=context.callbacks,
        cache=context.cache,
        extraction_strategy=extraction_strategy,
        extraction_num_threads=extract_graph_llm_settings.concurrent_requests,
        extraction_async_mode=extract_graph_llm_settings.async_mode,
        entity_types=config.extract_graph.entity_types,
        summarization_strategy=summarization_strategy,
        summarization_num_threads=summarization_llm_settings.concurrent_requests,
        context=context,  # 传递context参数以获取business_logger
        deduplication_config=deduplication_config,  # 传递实体消歧配置
        config=config,  # 传递config参数
    )
    
    # 检查是否成功提取了实体和关系
    if len(entities) == 0:
        context.callbacks.error("实体提取失败", "所有文本单元的实体提取都失败了，请检查输入文本质量和LLM配置", None)
        raise ValueError("所有文本单元的实体提取都失败了")
    
    if len(relationships) == 0:
        context.callbacks.warning("关系提取为空", "未提取到任何关系，知识图谱可能不完整")
    
    context.callbacks.progress(f"成功提取 {len(entities)} 个实体和 {len(relationships)} 个关系")

    # 将处理后的实体和关系数据写入存储
    await write_table_to_storage(entities, "entities", context.storage)
    await write_table_to_storage(relationships, "relationships", context.storage)

    # 如果启用了原始图快照,保存原始抽取数据
    if config.snapshots.raw_graph:
        await write_table_to_storage(raw_entities, "raw_entities", context.storage)
        await write_table_to_storage(
            raw_relationships, "raw_relationships", context.storage
        )

    return WorkflowFunctionOutput(
        result={
            "entities": entities,
            "relationships": relationships,
        }
    )


async def extract_graph(
    text_units: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    extraction_strategy: dict[str, Any] | None = None,
    extraction_num_threads: int = 4,
    extraction_async_mode: AsyncType = AsyncType.AsyncIO,
    entity_types: list[str] | None = None,
    summarization_strategy: dict[str, Any] | None = None,
    summarization_num_threads: int = 4,
    context: PipelineRunContext | None = None,  # 新增context参数以获取business_logger
    deduplication_config: dict[str, Any] | None = None,  # 实体消歧配置
    config: GraphRagConfig | None = None,  # 添加config参数以获取模型配置
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    执行完整的实体图抽取流程,包括提取、验证、消歧和摘要.
    
    该函数执行完整的图抽取流程:
    1. 使用LLM从文本单元中提取实体和关系
    2. 验证提取结果的有效性
    3. 保存原始抽取数据副本
    4. 执行实体消歧和描述摘要
    
    参数:
        text_units (pd.DataFrame): 包含文本内容的文本单元数据表.
        callbacks (WorkflowCallbacks): 工作流回调对象,用于进度追踪和错误处理.
        cache (PipelineCache): 流水线缓存对象,用于缓存LLM响应.
        extraction_strategy (dict[str, Any] | None): LLM提取策略配置.
        extraction_num_threads (int): 提取阶段并发线程数,默认为4.
        extraction_async_mode (AsyncType): 提取阶段异步执行模式.
        entity_types (list[str] | None): 指定的实体类型列表,可选.
        summarization_strategy (dict[str, Any] | None): 描述摘要策略配置.
        summarization_num_threads (int): 摘要阶段并发线程数,默认为4.
        context (PipelineRunContext | None): 流水线运行上下文,用于获取business_logger.
    
    返回:
        tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]: 
        返回(处理后实体, 处理后关系, 原始实体, 原始关系)的四元组.
    """
    # 使用LLM提取器从每个文本单元中提取图结构,后续需要合并
    extracted_entities, extracted_relationships = await extractor(
        text_units=text_units,
        callbacks=callbacks,
        cache=cache,
        text_column="text",
        id_column="id",
        strategy=extraction_strategy,
        async_mode=extraction_async_mode,
        entity_types=entity_types,
        num_threads=extraction_num_threads,
        business_logger=getattr(context, 'business_logger', None),  # 从context获取BusinessLogger
    )

    # 验证实体提取结果的有效性
    if not _validate_data(extracted_entities):
        error_msg = "实体提取失败: 在提取过程中未检测到任何实体."
        callbacks.error(error_msg)
        raise ValueError(error_msg)

    # 验证关系提取结果的有效性
    if not _validate_data(extracted_relationships):
        error_msg = "实体提取失败: 在提取过程中未检测到任何关系."
        callbacks.error(error_msg)
        raise ValueError(error_msg)

    # 在进行任何摘要处理之前,复制原始数据
    raw_entities = extracted_entities.copy()
    raw_relationships = extracted_relationships.copy()

    # 执行实体消歧和描述摘要处理
    entities, relationships = await get_summarized_entities_relationships(
        extracted_entities=extracted_entities,
        extracted_relationships=extracted_relationships,
        callbacks=callbacks,
        cache=cache,
        summarization_strategy=summarization_strategy,
        summarization_num_threads=summarization_num_threads,
        business_logger=getattr(context, 'business_logger', None),  # 从context获取BusinessLogger
        deduplication_config=deduplication_config,  # 传递消歧配置
        config=config,  # 传递config参数
    )

    return (entities, relationships, raw_entities, raw_relationships)


async def get_summarized_entities_relationships(
    extracted_entities: pd.DataFrame,
    extracted_relationships: pd.DataFrame,
    callbacks: WorkflowCallbacks,
    cache: PipelineCache,
    summarization_strategy: dict[str, Any] | None = None,
    summarization_num_threads: int = 4,
    business_logger=None,  # 新增BusinessLogger支持
    deduplication_config: dict[str, Any] | None = None,  # 实体消歧配置
    config: GraphRagConfig | None = None,  # 添加config参数以获取模型配置
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    对提取的实体和关系进行消歧和摘要处理.
    
    该函数负责实体消歧和描述摘要的生成:
    1. 实体消歧: 使用智能实体消歧器识别和合并指向同一实体的不同名称
    2. 描述摘要: 使用LLM生成实体和关系的简洁描述
    3. 数据合并: 将摘要信息合并回原始数据结构
    
    参数:
        extracted_entities (pd.DataFrame): 提取的原始实体数据.
        extracted_relationships (pd.DataFrame): 提取的原始关系数据.
        callbacks (WorkflowCallbacks): 工作流回调对象.
        cache (PipelineCache): 流水线缓存对象.
        summarization_strategy (dict[str, Any] | None): 描述摘要策略配置.
        summarization_num_threads (int): 摘要处理并发线程数.
        business_logger: 业务日志记录器.
        deduplication_config (dict[str, Any] | None): 实体消歧配置.
    
    返回:
        tuple[pd.DataFrame, pd.DataFrame]: 返回(处理后实体, 处理后关系)的元组.
    """
    
    # 🔍 智能实体消歧和合并
    if deduplication_config and deduplication_config.get("enabled", False):
        if business_logger:
            business_logger.log_technical_detail("开始执行智能实体消歧...")
        
        try:
            from azathoth.index.operations.entity_deduplication.entity_deduplicator import EntityDeduplicator
            from azathoth.language_model.manager import ModelManager
            
            # 获取消歧模型
            model_id = deduplication_config.get("model_id")
            if not model_id:
                model_id = deduplication_config.get("extract_graph_model_id")
            
            if model_id:
                # 获取模型配置
                model_config = config.get_language_model_config(model_id)
                
                # 创建消歧模型
                deduplication_model = ModelManager().get_or_create_chat_model(
                    name="entity_deduplication",
                    model_type=model_config.type,
                    config=model_config,
                    business_logger=business_logger,
                )
                
                # 创建消歧器
                output_dir = deduplication_config.get("output_dir")
                # 确保output_dir是Path对象
                if output_dir and not isinstance(output_dir, Path):
                    output_dir = Path(output_dir)
                deduplicator = EntityDeduplicator(output_dir=output_dir, business_logger=business_logger)
                
                # 执行消歧
                language = deduplication_config.get("language", "简体中文")
                num_threads = deduplication_config.get("num_threads", 4)
                extracted_entities, extracted_relationships = await deduplicator.run_full_deduplication(
                    entities_df=extracted_entities,
                    relationships_df=extracted_relationships,
                    model=deduplication_model,
                    language=language,
                    num_threads=num_threads,
                    callbacks=callbacks
                )
                
                if business_logger:
                    business_logger.log_technical_detail("智能实体消歧完成")
            else:
                if business_logger:
                    business_logger.log_technical_detail("未配置消歧模型，跳过实体消歧")
                    
        except Exception as e:
            if business_logger:
                business_logger.log_technical_detail(f"实体消歧失败: {str(e)}，继续后续流程")
            else:
                # 如果没有business_logger，使用普通logger作为备用
                logger.error(f"实体消歧失败: {str(e)}")
    else:
        if business_logger:
            business_logger.log_technical_detail("实体消歧未启用，跳过消歧步骤")
    
    # 暂时使用原始实体数据,不进行消歧处理
    resolved_entities = extracted_entities
    
    # 使用LLM生成实体和关系的描述摘要
    entity_summaries, relationship_summaries = await summarize_descriptions(
        entities_df=resolved_entities,
        relationships_df=extracted_relationships,
        callbacks=callbacks,
        cache=cache,
        strategy=summarization_strategy,
        num_threads=summarization_num_threads,
        business_logger=business_logger,  # 传递BusinessLogger (这里的business_logger是函数参数)
    )

    # 将关系摘要合并到关系数据中
    relationships = extracted_relationships.drop(columns=["description"]).merge(
        relationship_summaries, on=["source", "target"], how="left"
    )

    # 将实体摘要合并到实体数据中
    resolved_entities.drop(columns=["description"], inplace=True)
    entities = resolved_entities.merge(entity_summaries, on="title", how="left")
    return entities, relationships


def _validate_data(df: pd.DataFrame) -> bool:
    """
    验证DataFrame是否包含有效数据.
    
    参数:
        df (pd.DataFrame): 需要验证的数据表.
    
    返回:
        bool: 如果数据表包含数据则返回True,否则返回False.
    """
    return len(df) > 0
